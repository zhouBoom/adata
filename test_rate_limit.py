# -*- coding: utf-8 -*-
"""
@desc: 测试频率限制功能
@author: 1nchaos
@time:2026/3/5
"""
import time
import sys
import os

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from adata.common import requests


def test_default_rate_limit():
    """测试默认频率限制（30次/分钟）"""
    print("测试默认频率限制（30次/分钟）")
    start_time = time.time()
    url = "http://example.com"
    count = 0
    
    # 发送35次请求，应该会在第31次时触发限制
    for i in range(35):
        start_request = time.time()
        try:
            res = requests.request('get', url)
            count += 1
            print(f"请求 {i+1} 成功，耗时: {time.time() - start_request:.2f}s")
        except Exception as e:
            print(f"请求 {i+1} 失败: {e}")
    
    end_time = time.time()
    total_time = end_time - start_time
    print(f"总共发送 {count} 次请求，总耗时: {total_time:.2f}s")
    print(f"平均耗时: {total_time/count:.2f}s/次")
    print("测试默认频率限制完成\n")


def test_custom_rate_limit():
    """测试自定义频率限制"""
    print("测试自定义频率限制（10次/分钟）")
    # 设置自定义频率限制
    requests.set_rate_limit('example.com', 10)
    
    start_time = time.time()
    url = "http://example.com"
    count = 0
    
    # 发送15次请求，应该会在第11次时触发限制
    for i in range(15):
        start_request = time.time()
        try:
            res = requests.request('get', url)
            count += 1
            print(f"请求 {i+1} 成功，耗时: {time.time() - start_request:.2f}s")
        except Exception as e:
            print(f"请求 {i+1} 失败: {e}")
    
    end_time = time.time()
    total_time = end_time - start_time
    print(f"总共发送 {count} 次请求，总耗时: {total_time:.2f}s")
    print(f"平均耗时: {total_time/count:.2f}s/次")
    print("测试自定义频率限制完成\n")


def test_multiple_domains():
    """测试多个域名的独立频率限制"""
    print("测试多个域名的独立频率限制")
    # 设置不同域名的不同限制
    requests.set_rate_limit('example.com', 5)
    requests.set_rate_limit('baidu.com', 10)
    
    start_time = time.time()
    
    # 测试第一个域名
    print("测试 example.com（5次/分钟）")
    url1 = "http://example.com"
    count1 = 0
    for i in range(7):
        start_request = time.time()
        try:
            res = requests.request('get', url1)
            count1 += 1
            print(f"example.com 请求 {i+1} 成功，耗时: {time.time() - start_request:.2f}s")
        except Exception as e:
            print(f"example.com 请求 {i+1} 失败: {e}")
    
    # 测试第二个域名
    print("\n测试 baidu.com（10次/分钟）")
    url2 = "http://baidu.com"
    count2 = 0
    for i in range(12):
        start_request = time.time()
        try:
            res = requests.request('get', url2)
            count2 += 1
            print(f"baidu.com 请求 {i+1} 成功，耗时: {time.time() - start_request:.2f}s")
        except Exception as e:
            print(f"baidu.com 请求 {i+1} 失败: {e}")
    
    end_time = time.time()
    total_time = end_time - start_time
    print(f"\n总共发送 {count1 + count2} 次请求，总耗时: {total_time:.2f}s")
    print("测试多个域名的独立频率限制完成")


if __name__ == '__main__':
    test_default_rate_limit()
    # 等待1分钟，避免影响下一个测试
    print("等待1分钟，重置频率限制...")
    time.sleep(60)
    test_custom_rate_limit()
    # 等待1分钟，避免影响下一个测试
    print("等待1分钟，重置频率限制...")
    time.sleep(60)
    test_multiple_domains()
