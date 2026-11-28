#!/usr/bin/env python3
"""迷你 Web 服务器：亲手学 HTTP 模型用。只监听 127.0.0.1，不对外。
模型：监听 socket -> 绑定 -> 监听 -> 循环接受 -> 读请求 -> 回响应 -> 关连接。
路由：GET / -> 一句问候；GET /hello?name=xx -> 打招呼；其他 -> 404。
"""
import socket, urllib.parse

HOST, PORT = "127.0.0.1", 8899

def handle(raw):
    try:
        line = raw.decode(errors="ignore").splitlines()[0]
        method, path, _ = line.split(" ", 2)
    except Exception:
        return b"HTTP/1.1 400 Bad Request\r\n\r\nBad Request"
    parsed = urllib.parse.urlparse(path)
    qs = urllib.parse.parse_qs(parsed.query)
    if parsed.path == "/":
        body = "你好，这是迷你 Web 服务器，来自云电脑本地回环。"
    elif parsed.path == "/hello":
        name = qs.get("name", ["朋友"])[0]
        body = f"你好，{name}！请求方法是 {method}，路径是 {parsed.path}。"
    else:
        return "HTTP/1.1 404 Not Found\r\nContent-Type: text/plain; charset=utf-8\r\n\r\n没这个页面".encode()
    b = body.encode()
    return b"HTTP/1.1 200 OK\r\nContent-Type: text/plain; charset=utf-8\r\nContent-Length: " + str(len(b)).encode() + b"\r\n\r\n" + b

def main():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((HOST, PORT))
    s.listen(5)
    print(f"Serving HTTP on {HOST}:{PORT} ...")
    while True:
        conn, addr = s.accept()
        try:
            data = conn.recv(4096)
            if data:
                print(f"收到 {addr}：{data.decode(errors='ignore').splitlines()[0]}")
                conn.sendall(handle(data))
        finally:
            conn.close()

if __name__ == "__main__":
    main()
