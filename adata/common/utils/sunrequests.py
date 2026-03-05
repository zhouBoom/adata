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
from urllib.parse import urlparse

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


class RateLimiter:
    """
    基于域名的频率限制器
    支持按域名设置每分钟最大请求次数
    """
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._init()
        return cls._instance

    def _init(self):
        # 存储每个域名的请求记录 {domain: [(timestamp, count), ...]}
        self._domain_records = {}
        # 存储每个域名的限制配置 {domain: max_requests_per_minute}
        self._domain_limits = {}
        # 默认每分钟最大请求次数
        self._default_limit = 30
        # 锁保护
        self._records_lock = threading.Lock()

    def set_default_limit(self, limit: int):
        """
        设置默认的频率限制（每分钟请求次数）
        :param limit: 每分钟最大请求次数
        """
        self._default_limit = limit

    def set_domain_limit(self, domain: str, limit: int):
        """
        为特定域名设置频率限制
        :param domain: 域名，如 'eastmoney.com'
        :param limit: 每分钟最大请求次数
        """
        self._domain_limits[domain] = limit

    def get_domain_limit(self, domain: str) -> int:
        """
        获取域名的频率限制
        :param domain: 域名
        :return: 每分钟最大请求次数
        """
        return self._domain_limits.get(domain, self._default_limit)

    def _get_domain(self, url: str) -> str:
        """
        从URL中提取域名
        :param url: 请求URL
        :return: 域名
        """
        try:
            parsed = urlparse(url)
            domain = parsed.netloc
            # 移除端口
            if ':' in domain:
                domain = domain.split(':')[0]
            return domain
        except Exception:
            return url

    def acquire(self, url: str):
        """
        获取请求许可，如果超过频率限制则等待
        :param url: 请求URL
        """
        domain = self._get_domain(url)
        limit = self.get_domain_limit(domain)

        with self._records_lock:
            now = time.time()
            window_start = now - 60  # 60秒窗口

            # 获取或创建该域名的请求记录
            if domain not in self._domain_records:
                self._domain_records[domain] = []

            records = self._domain_records[domain]

            # 清理过期的记录
            records = [r for r in records if r[0] > window_start]

            # 计算当前窗口内的请求次数
            current_count = sum(r[1] for r in records)

            # 如果超过限制，计算需要等待的时间
            if current_count >= limit:
                # 找到最早的记录，计算需要等待的时间
                if records:
                    wait_time = 60 - (now - records[0][0]) + 0.1
                    if wait_time > 0:
                        time.sleep(wait_time)
                        # 递归调用，等待后重新检查
                        return self.acquire(url)

            # 添加当前请求记录
            records.append((now, 1))
            self._domain_records[domain] = records


class SunRequests(object):
    def __init__(self, sun_proxy: SunProxy = None) -> None:
        super().__init__()
        self.sun_proxy = sun_proxy
        self._rate_limiter = RateLimiter()

    def set_rate_limit(self, limit: int):
        """
        设置默认的频率限制（每分钟请求次数）
        :param limit: 每分钟最大请求次数
        """
        self._rate_limiter.set_default_limit(limit)

    def set_domain_rate_limit(self, domain: str, limit: int):
        """
        为特定域名设置频率限制
        :param domain: 域名，如 'eastmoney.com'
        :param limit: 每分钟最大请求次数
        """
        self._rate_limiter.set_domain_limit(domain, limit)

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
        # 0. 频率限制检查
        if url:
            self._rate_limiter.acquire(url)

        # 1. 获取设置代理
        proxies = self.__get_proxies(proxies)
        # 2. 请求数据结果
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
