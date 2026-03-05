# -*- coding: utf-8 -*-
"""
代理:https://jahttp.zhimaruanjian.com/getapi/

@desc: adata 请求工具类
@author: 1nchaos
@time:2023/3/30
@log: 封装请求次数
"""

import threading
import time

import requests


class SunProxy(object):
    _data = {}
    _instance_lock = threading.Lock()

    def __init__(self):
        pass

    def __new__(cls, *args, **kwargs):
        if not hasattr(SunProxy, "_instance"):
            with SunProxy._instance_lock:
                if not hasattr(SunProxy, "_instance"):
                    SunProxy._instance = object.__new__(cls)

    @classmethod
    def set(cls, key, value):
        cls._data[key] = value

    @classmethod
    def get(cls, key):
        return cls._data.get(key)

    @classmethod
    def delete(cls, key):
        if key in cls._data:
            del cls._data[key]


class SunRequests(object):
    def __init__(self, sun_proxy: SunProxy = None) -> None:
        super().__init__()
        self.sun_proxy = sun_proxy
        # 频率限制：{domain: {'count': int, 'reset_time': float}}
        self.rate_limit = {}
        # 默认每分钟请求次数限制
        self.default_limit = 30

    def request(self, method='get', url=None, times=3, retry_wait_time=1588, proxies=None, wait_time=None, **kwargs):
        """
        简单封装的请求，参考requests，增加循环次数和次数之间的等待时间
        :param proxies: 代理配置
        :param method: 请求方法： get；post
        :param url: url
        :param times: 次数，int
        :param retry_wait_time: 重试等待时间，毫秒
        :param wait_time: 等待时间：毫秒；表示每个请求的间隔时间，在请求之前等待sleep，主要用于防止请求太频繁的限制。
        :param kwargs: 其它 requests 参数，用法相同
        :return: res
        """
        # 1. 检查频率限制
        self.__check_rate_limit(url)
        # 2. 获取设置代理
        proxies = self.__get_proxies(proxies)
        # 3. 请求数据结果
        res = None
        for i in range(times):
            if wait_time:
                time.sleep(wait_time / 1000)
            res = requests.request(method=method, url=url, proxies=proxies, **kwargs)
            if res.status_code in (200, 404):
                return res
            time.sleep(retry_wait_time / 1000)
            if i == times - 1:
                return res
        return res

    def set_rate_limit(self, domain, limit):
        """
        设置域名的请求频率限制
        :param domain: 域名
        :param limit: 每分钟请求次数限制
        """
        self.rate_limit[domain] = {'limit': limit}

    def __check_rate_limit(self, url):
        """
        检查频率限制
        :param url: 请求URL
        :return: True 表示通过，False 表示需要等待
        """
        from urllib.parse import urlparse
        parsed_url = urlparse(url)
        domain = parsed_url.netloc
        
        current_time = time.time()
        
        # 检查是否存在该域名的限制配置
        if domain not in self.rate_limit:
            # 默认为30次/分钟
            self.rate_limit[domain] = {'limit': self.default_limit, 'count': 0, 'reset_time': current_time + 60}
        
        domain_info = self.rate_limit[domain]
        
        # 检查是否需要重置计数
        if current_time >= domain_info.get('reset_time', 0):
            domain_info['count'] = 0
            domain_info['reset_time'] = current_time + 60
        
        # 检查是否超过限制
        if domain_info['count'] >= domain_info['limit']:
            # 计算需要等待的时间
            wait_time = domain_info['reset_time'] - current_time
            if wait_time > 0:
                time.sleep(wait_time)
                # 重置计数
                domain_info['count'] = 0
                domain_info['reset_time'] = time.time() + 60
        
        # 增加计数
        domain_info['count'] += 1
        return True

    def __get_proxies(self, proxies):
        """
        获取代理配置
        """
        if proxies is None:
            proxies = {}
        is_proxy = SunProxy.get('is_proxy')
        ip = SunProxy.get('ip')
        proxy_url = SunProxy.get('proxy_url')
        if not ip and is_proxy and proxy_url:
            ip = requests.get(url=proxy_url).text.replace('\r\n', '') \
                .replace('\r', '').replace('\n', '').replace('\t', '')
        if is_proxy and ip:
            proxies = {'https': f"http://{ip}", 'http': f"http://{ip}"}
        return proxies


sun_requests = SunRequests()
