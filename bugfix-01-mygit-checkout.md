# 修 bug 记录 01：迷你 Git checkout 切回旧版本后，已删除的文件残留

- 项目：~/workspace/byox-practice/mygit.py（自己的练手项目，非他人生产代码）
- 发现：checkout 只把目标版本有的文件写回工作区，不处理目标版本里已经没有的文件。
- 复现：v1 有 a.txt、keep.txt；v2 改 a.txt 并新增 b.txt；checkout 回 v1 后，旧版 b.txt 还留在工作区，工作区与 v1 不一致。
- 修复：checkout 时先读旧 index，只删除“旧 index 里有、目标版本里没有”的已跟踪文件；未跟踪文件不动。
- 回归测试（/tmp/mygit-test，真实跑通）：
  - v1 提交 980b882c，v2 提交 fbad7fbd。
  - checkout 回 v1：恢复 2 个文件，删除 1 个文件；ls 只剩 a.txt、keep.txt，a.txt 内容回到 v1，b.txt 已删除。
  - 再 checkout 回 v2：恢复 3 个文件；新建的未跟踪文件 mine.txt 仍在，未被误删。
- 边界说明：本修复不处理“未提交的修改被 checkout 覆盖”问题，那是下一个 bug 记录的范围；也不做分支切换。
