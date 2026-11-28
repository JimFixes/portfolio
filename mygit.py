#!/usr/bin/env python3
"""迷你 Git：亲手学 Git 核心模型用。只用标准库。
对象格式：头部 "类型 长度\\0" + 内容，整体 zlib 压缩，SHA-1 做名字。
仓库结构：.mygit/objects/xx/yyyy、.mygit/refs/heads/、.mygit/HEAD
命令：init, hash-object [-w] <文件>, cat-file <哈希>, commit -m <说明>, log
"""
import hashlib, json, os, sys, zlib

def repo_root():
    d = os.getcwd()
    while True:
        if os.path.isdir(os.path.join(d, ".mygit")):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            raise SystemExit("不在迷你 Git 仓库里，先跑 init")
        d = parent

def obj_path(root, sha):
    return os.path.join(root, ".mygit", "objects", sha[:2], sha[2:])

def write_obj(root, typ, data):
    header = f"{typ} {len(data)}\0".encode()
    full = header + data
    sha = hashlib.sha1(full).hexdigest()
    path = obj_path(root, sha)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path):
        with open(path, "wb") as f:
            f.write(zlib.compress(full))
    return sha

def read_obj(root, sha):
    with open(obj_path(root, sha), "rb") as f:
        full = zlib.decompress(f.read())
    header, _, data = full.partition(b"\0")
    typ, size = header.decode().split(" ")
    assert int(size) == len(data), "对象长度对不上"
    return typ, data

def cmd_init():
    root = os.getcwd()
    for sub in ["objects", "refs/heads"]:
        os.makedirs(os.path.join(root, ".mygit", sub), exist_ok=True)
    with open(os.path.join(root, ".mygit", "HEAD"), "w") as f:
        f.write("ref: refs/heads/main\n")
    print(f"已初始化迷你 Git 仓库：{root}/.mygit")

def cmd_hash_object(args):
    root = repo_root()
    write = "-w" in args
    fname = args[-1]
    with open(fname, "rb") as f:
        data = f.read()
    sha = write_obj(root, "blob", data) if write else hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
    print(sha)

def cmd_cat_file(args):
    root = repo_root()
    typ, data = read_obj(root, args[-1])
    sys.stdout.buffer.write(data)

def build_tree(root, directory):
    """递归把工作区文件写成 tree 对象，跳过 .mygit 本身。返回 tree 的哈希。"""
    entries = []
    for name in sorted(os.listdir(directory)):
        if name == ".mygit":
            continue
        path = os.path.join(directory, name)
        if os.path.isdir(path):
            sha = build_tree(root, path)
            entries.append((name, "tree", sha))
        elif os.path.isfile(path):
            with open(path, "rb") as f:
                data = f.read()
            sha = write_obj(root, "blob", data)
            entries.append((name, "blob", sha))
    body = b""
    for name, typ, sha in entries:
        body += f"{typ} {name}\0".encode() + bytes.fromhex(sha)
    return write_obj(root, "tree", body)

def parse_tree(data):
    entries, i = [], 0
    while i < len(data):
        j = data.index(b"\0", i)
        typ, name = data[i:j].decode().split(" ", 1)
        sha = data[j+1:j+21].hex()
        entries.append((name, typ, sha))
        i = j + 21
    return entries

def head_ref_path(root):
    with open(os.path.join(root, ".mygit", "HEAD")) as f:
        ref = f.read().strip().split(" ", 1)[1]
    return os.path.join(root, ".mygit", ref)

def index_path(root):
    return os.path.join(root, ".mygit", "index")

def load_index(root):
    p = index_path(root)
    if os.path.exists(p):
        with open(p) as f:
            return json.load(f)
    return {}

def save_index(root, idx):
    with open(index_path(root), "w") as f:
        json.dump(idx, f, sort_keys=True)

def blob_sha(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()

def cmd_add(args):
    root = repo_root()
    idx = load_index(root)
    for fname in args:
        with open(fname, "rb") as f:
            data = f.read()
        sha = write_obj(root, "blob", data)
        idx[fname] = sha
        print(f"暂存 {fname} -> {sha}")
    save_index(root, idx)

def tree_from_index(root, idx):
    body = b""
    for name in sorted(idx):
        body += f"blob {name}\0".encode() + bytes.fromhex(idx[name])
    return write_obj(root, "tree", body)

def flatten_tree(root, tree_sha, prefix=""):
    typ, data = read_obj(root, tree_sha)
    assert typ == "tree"
    out = {}
    for name, etyp, sha in parse_tree(data):
        path = f"{prefix}{name}"
        if etyp == "blob":
            out[path] = sha
        else:
            out.update(flatten_tree(root, sha, prefix + name + "/"))
    return out

def cmd_status(args):
    root = repo_root()
    idx = load_index(root)
    # HEAD 的 tree
    ref_path = head_ref_path(root)
    head_files = {}
    if os.path.exists(ref_path):
        with open(ref_path) as f:
            head_sha = f.read().strip()
        if head_sha:
            _, data = read_obj(root, head_sha)
            tree_sha = [l for l in data.decode().splitlines() if l.startswith("tree ")][0].split()[1]
            head_files = flatten_tree(root, tree_sha)
    staged = [p for p, s in idx.items() if head_files.get(p) != s]
    modified = []
    for p, s in idx.items():
        if os.path.exists(p):
            with open(p, "rb") as f:
                if blob_sha(f.read()) != s:
                    modified.append(p)
    work = [f for f in os.listdir(root) if os.path.isfile(f) and f != ".mygit"]
    untracked = [f for f in work if f not in idx]
    print("已暂存（相对 HEAD 有变化）:", staged or "无")
    print("已修改未暂存:", modified or "无")
    print("未跟踪:", untracked or "无")

def cmd_checkout(args):
    root = repo_root()
    target = args[0]
    if target == "HEAD":
        ref_path = head_ref_path(root)
        with open(ref_path) as f:
            target = f.read().strip()
    typ, data = read_obj(root, target)
    assert typ == "commit"
    tree_sha = [l for l in data.decode().splitlines() if l.startswith("tree ")][0].split()[1]
    files = flatten_tree(root, tree_sha)
    for path, sha in files.items():
        _, blob = read_obj(root, sha)
        os.makedirs(os.path.dirname(os.path.join(root, path)) or root, exist_ok=True)
        with open(os.path.join(root, path), "wb") as f:
            f.write(blob)
    save_index(root, files)
    print(f"已切换到 {target}，恢复 {len(files)} 个文件")

def cmd_commit(args):
    root = repo_root()
    msg = args[args.index("-m") + 1] if "-m" in args else "no message"
    idx = load_index(root)
    tree_sha = tree_from_index(root, idx) if idx else build_tree(root, root)
    ref_path = head_ref_path(root)
    parent = ""
    if os.path.exists(ref_path):
        with open(ref_path) as f:
            parent = f.read().strip()
    body = f"tree {tree_sha}\n"
    if parent:
        body += f"parent {parent}\n"
    body += f"\n{msg}\n"
    sha = write_obj(root, "commit", body.encode())
    with open(ref_path, "w") as f:
        f.write(sha + "\n")
    print(f"提交 {sha}（tree {tree_sha}）")

def cmd_log(args):
    root = repo_root()
    ref_path = head_ref_path(root)
    if not os.path.exists(ref_path):
        print("还没有提交")
        return
    with open(ref_path) as f:
        sha = f.read().strip()
    while sha:
        typ, data = read_obj(root, sha)
        assert typ == "commit"
        head, _, msg = data.decode().partition("\n\n")
        print(f"commit {sha}")
        for line in head.splitlines():
            print(f"  {line}")
        print(f"  {msg.strip()}\n")
        parent = ""
        for line in head.splitlines():
            if line.startswith("parent "):
                parent = line.split(" ", 1)[1]
        sha = parent

def main():
    if len(sys.argv) < 2:
        print("用法：mygit init | hash-object [-w] <文件> | cat-file <哈希> | commit -m <说明> | log")
        return
    cmd, args = sys.argv[1], sys.argv[2:]
    {"init": cmd_init, "hash-object": lambda: cmd_hash_object(args),
     "cat-file": lambda: cmd_cat_file(args), "commit": lambda: cmd_commit(args),
     "log": lambda: cmd_log(args), "add": lambda: cmd_add(args),
     "status": lambda: cmd_status(args), "checkout": lambda: cmd_checkout(args)}[cmd]()

if __name__ == "__main__":
    main()
