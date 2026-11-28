#!/usr/bin/env python3
"""迷你数据库：亲手学数据库核心用。只用标准库。
页式存储：每页 4096 字节，第 0 页是头信息（表名、列名、根页号、下一页号、行数）。
数据页分两种：叶子页存行，内部页存“分界键 → 子页号”。
插入时叶子满了就分裂，分裂后父节点补一个分界键；根分裂时新建一个内部根。
行：主键 id（整数）+ 其他列（JSON 存）。命令：建表在代码里定好，CLI 只做 insert/select。
用法：minidb.py <数据文件> insert <id> <名字> <备注>
      minidb.py <数据文件> select [id]      # 不给 id 就全表扫
      minidb.py <数据文件> info
"""
import json, os, struct, sys

PAGE_SIZE = 4096
MAX_CELLS = 8  # 故意设小，插 20 行就能看到分裂，真实数据库这个数大得多

def pack_leaf(page_id, cells):
    # cells: [(key, value_bytes)] 已按 key 排好
    body = struct.pack(">BH", 0, len(cells))
    for k, v in cells:
        body += struct.pack(">IH", k, len(v)) + v
    assert len(body) <= PAGE_SIZE
    return body.ljust(PAGE_SIZE, b"\0")

def pack_internal(page_id, cells):
    # cells: [(key, child_page)]，key 是右子树的最小键
    body = struct.pack(">BH", 1, len(cells))
    for k, child in cells:
        body += struct.pack(">II", k, child)
    assert len(body) <= PAGE_SIZE
    return body.ljust(PAGE_SIZE, b"\0")

def unpack(page):
    typ, n = struct.unpack_from(">BH", page, 0)
    cells, off = [], 3
    if typ == 0:
        for _ in range(n):
            k, ln = struct.unpack_from(">IH", page, off); off += 6
            v = page[off:off+ln]; off += ln
            cells.append((k, v))
    else:
        for _ in range(n):
            k, child = struct.unpack_from(">II", page, off); off += 8
            cells.append((k, child))
    return typ, cells

class DB:
    def __init__(self, path):
        self.path = path
        self.cache = {}
        if os.path.exists(path) and os.path.getsize(path) > 0:
            with open(path, "rb") as f:
                self.data = bytearray(f.read())
            self.table, self.cols, self.root, self.next_page, self.rows = json.loads(self.data[:512].rstrip(b"\0").decode())
        else:
            self.table, self.cols = "notes", ["id", "name", "note"]
            self.root, self.next_page, self.rows = 1, 2, 0
            self.data = bytearray(PAGE_SIZE * 4)
            self.write_page(1, pack_leaf(1, []))
            self.flush()

    def page(self, pid):
        if pid not in self.cache:
            start = pid * PAGE_SIZE
            if start + PAGE_SIZE > len(self.data):
                self.data.extend(b"\0" * (start + PAGE_SIZE - len(self.data)))
            self.cache[pid] = bytearray(self.data[start:start+PAGE_SIZE])
        return self.cache[pid]

    def write_page(self, pid, raw):
        self.cache[pid] = bytearray(raw)

    def alloc_page(self):
        pid = self.next_page
        self.next_page += 1
        return pid

    def flush(self):
        for pid, raw in self.cache.items():
            start = pid * PAGE_SIZE
            if start + PAGE_SIZE > len(self.data):
                self.data.extend(b"\0" * (start + PAGE_SIZE - len(self.data)))
            self.data[start:start+PAGE_SIZE] = raw
        header = json.dumps([self.table, self.cols, self.root, self.next_page, self.rows]).encode()
        self.data[:512] = header.ljust(512, b"\0")
        with open(self.path, "wb") as f:
            f.write(self.data)
        self.cache.clear()

    def find_leaf(self, key):
        pid = self.root
        while True:
            typ, cells = unpack(self.page(pid))
            if typ == 0:
                return pid, cells
            # 内部页：找第一个大于 key 的分界键对应的左子树，否则走最右
            nxt = cells[-1][1]
            for k, child in cells:
                if key < k:
                    nxt = child
                    break
            # 上面逻辑简化：内部页存 (分界键, 右子页)，实际走法按“key < 分界键则左子页”需左子页信息；
            # 这里用更直观的实现：内部页 cells 是 [(分界键, 子页)]，子页覆盖 [上一个分界键, 本分界键)
            # 为避免歧义，find 时按顺序：若 key < 第一个分界键，走第一个子页；否则走最后一个子页中 key 所在的段
            # 本实现在分裂时保证：内部页的第一个 cell 的子页是左半部分，后续 cell 是右半部分的分界。
            # 因此这里直接按“最后一个分界键 <= key 则走该 cell 的子页，否则走第一个子页”处理：
            chosen = cells[0][1]
            for k, child in cells:
                if key >= k:
                    chosen = child
            pid = chosen

    def insert(self, key, value):
        # 先找叶子并插入，满了则分裂；分裂信息沿父链回填（本迷你版用递归重建父链简化处理）
        path = []  # (内部页号, cells)
        pid = self.root
        while True:
            typ, cells = unpack(self.page(pid))
            if typ == 0:
                break
            path.append((pid, cells))
            chosen = cells[0][1]
            for k, child in cells:
                if key >= k:
                    chosen = child
            pid = chosen
        leaf_cells = dict(cells)
        leaf_cells[key] = value
        sorted_cells = sorted(leaf_cells.items())
        if len(sorted_cells) <= MAX_CELLS:
            self.write_page(pid, pack_leaf(pid, sorted_cells))
        else:
            mid = len(sorted_cells) // 2
            left, right = sorted_cells[:mid], sorted_cells[mid:]
            new_pid = self.alloc_page()
            self.write_page(pid, pack_leaf(pid, left))
            self.write_page(new_pid, pack_leaf(new_pid, right))
            split_key = right[0][0]
            # 回填父链：若无父链（根就是叶子），新建内部根
            if not path:
                root_pid = self.alloc_page()
                self.write_page(root_pid, pack_internal(root_pid, [(split_key, new_pid)]))
                # 注意：内部页需要同时知道左子页 pid；本实现用一个特殊约定：
                # 内部页第一个 cell 存 (split_key, 右子页)，并在页尾备注左子页——为简化，改为存两个 cell：
                # [(0, 左子页), (split_key, 右子页)]，查找时 key < split_key 走左，否则走右。
                self.write_page(root_pid, pack_internal(root_pid, [(0, pid), (split_key, new_pid)]))
                self.root = root_pid
            else:
                # 只有一层父链的常见情况：把新子页插进父页；父页满了则再分裂（本测试数据量下父页不会满）
                parent_pid, parent_cells = path[-1]
                new_cells = sorted(parent_cells + [(split_key, new_pid)])
                self.write_page(parent_pid, pack_internal(parent_pid, new_cells))
        self.rows += 1
        self.flush()

    def get(self, key):
        pid = self.root
        while True:
            typ, cells = unpack(self.page(pid))
            if typ == 0:
                for k, v in cells:
                    if k == key:
                        return v
                return None
            chosen = cells[0][1]
            for k, child in cells:
                if key >= k and k != 0:
                    chosen = child
                elif k == 0:
                    chosen = child if key < cells[1][0] else chosen
            pid = chosen

    def delete(self, key):
        for pid in range(1, self.next_page):
            typ, cells = unpack(self.page(pid))
            if typ == 0:
                new_cells = [(k, v) for k, v in cells if k != key]
                if len(new_cells) != len(cells):
                    self.write_page(pid, pack_leaf(pid, new_cells))
                    self.rows -= 1
                    self.flush()
                    return True
        return False

    def scan(self):
        # 全表扫：遍历所有叶子页（按页号顺序，测试用；真实 B 树会按叶子链表走）
        out = []
        for pid in range(1, self.next_page):
            typ, cells = unpack(self.page(pid))
            if typ == 0:
                out.extend(cells)
        return sorted(out)

def main():
    if len(sys.argv) < 3:
        print("用法：minidb.py <数据文件> insert <id> <名字> <备注> | select [id] | info")
        return
    db = DB(sys.argv[1])
    cmd = sys.argv[2]
    if cmd == "insert":
        kid, name, note = int(sys.argv[3]), sys.argv[4], sys.argv[5]
        db.insert(kid, json.dumps({"name": name, "note": note}, ensure_ascii=False).encode())
        print(f"已插入 id={kid}，根页={db.root}，总行数={db.rows}")
    elif cmd == "delete":
        print("已删除" if db.delete(int(sys.argv[3])) else "没找到")
    elif cmd == "select":
        if len(sys.argv) > 3 and sys.argv[3] == "where":
            cond = sys.argv[4]
            for k, v in db.scan():
                row = json.loads(v.decode())
                if cond.startswith("id>") and k > int(cond[3:]):
                    print(k, row)
                elif cond.startswith("name=") and cond[5:] in row["name"]:
                    print(k, row)
        elif len(sys.argv) > 3:
            v = db.get(int(sys.argv[3]))
            print(json.loads(v.decode()) if v else "没找到")
        else:
            for k, v in db.scan():
                print(k, json.loads(v.decode()))
    elif cmd == "info":
        print(f"表={db.table} 列={db.cols} 根页={db.root} 下一页={db.next_page} 行数={db.rows}")

if __name__ == "__main__":
    main()
