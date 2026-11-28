#!/usr/bin/env python3
"""网络包解析动手：不建真网卡、不碰 live 路由，只用字节拼包再解析。
注意：本公开版里的 IP 均为虚构示例地址，原练习版里的真实局域网地址已替换。

拼一个以太网帧：目的 MAC、源 MAC、类型 0x0806（ARP），里面是 ARP 请求；
再拼一个以太网帧：类型 0x0800（IPv4），里面是 IP 头 + TCP 头（SYN）。
解析时按偏移切字段，验证类型、操作码、协议、端口，打印出来。
"""
import struct, socket

def mac(b):
    return ":".join(f"{x:02x}" for x in b)

def parse_eth(frame):
    dmac, smac, etype = frame[:6], frame[6:12], struct.unpack(">H", frame[12:14])[0]
    print(f"以太网：目的 {mac(dmac)}，源 {mac(smac)}，类型 0x{etype:04x}（{'ARP' if etype==0x0806 else 'IPv4' if etype==0x0800 else '其他'}）")
    return etype, frame[14:]

def parse_arp(payload):
    hwtype, protype, hwsize, prosize, opcode = struct.unpack(">HHBBH", payload[:8])
    smac, sip, dmac, dip = payload[8:14], payload[14:18], payload[18:24], payload[24:28]
    print(f"ARP：硬件类型 {hwtype}（1=以太网），协议类型 0x{protype:04x}（IPv4），操作码 {opcode}（1=请求，2=应答）")
    print(f"ARP：发送方 MAC {mac(smac)} IP {socket.inet_ntoa(sip)}，目标 MAC {mac(dmac)} IP {socket.inet_ntoa(dip)}")

def parse_ip(payload):
    ver_ihl, proto = payload[0], payload[9]
    src, dst = socket.inet_ntoa(payload[12:16]), socket.inet_ntoa(payload[16:20])
    print(f"IPv4：版本 {ver_ihl>>4}，头长 {(ver_ihl&0xf)*4} 字节，协议 {proto}（6=TCP），源 {src}，目的 {dst}")
    return proto, payload[(ver_ihl & 0xf) * 4:]

def parse_tcp(payload):
    sport, dport, flags = struct.unpack(">HH", payload[:4])[0], struct.unpack(">H", payload[2:4])[0], payload[13]
    print(f"TCP：源端口 {sport}，目的端口 {dport}，标志 0x{flags:02x}（SYN=0x02，ACK=0x10，SYN+ACK=0x12）")

def main():
    # ARP 请求帧
    arp = struct.pack(">HHBBH", 1, 0x0800, 6, 4, 1)
    arp += bytes.fromhex("aabbccddeeff") + socket.inet_aton("10.20.30.17")
    arp += bytes.fromhex("000000000000") + socket.inet_aton("10.20.30.1")
    frame = bytes.fromhex("ffffffffffff") + bytes.fromhex("aabbccddeeff") + struct.pack(">H", 0x0806) + arp
    print("--- ARP 请求 ---")
    etype, rest = parse_eth(frame)
    parse_arp(rest)
    # IPv4 + TCP SYN 帧
    ip = struct.pack(">BBHHHBBH", 0x45, 0, 40, 0, 0, 64, 6, 0) + socket.inet_aton("10.20.30.17") + socket.inet_aton("93.184.216.34")
    tcp = struct.pack(">HHIIBBHHH", 12345, 443, 0, 0, 0x50, 0x02, 8192, 0, 0)
    frame2 = bytes.fromhex("001122334455") + bytes.fromhex("aabbccddeeff") + struct.pack(">H", 0x0800) + ip + tcp
    print("--- IPv4 + TCP SYN ---")
    etype, rest = parse_eth(frame2)
    proto, rest2 = parse_ip(rest)
    parse_tcp(rest2)

if __name__ == "__main__":
    main()
