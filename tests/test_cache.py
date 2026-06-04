import time

from utils.cache import ttl_cache


class TestTTLCache:
    def _make_funcs(self, ttl=60):
        ca = [0]
        cb = [0]

        @ttl_cache(max_age_minutes=ttl)
        def func_a(x):
            ca[0] += 1
            return x

        @ttl_cache(max_age_minutes=ttl)
        def func_b(x):
            cb[0] += 1
            return x * 2

        return func_a, func_b, ca, cb

    def test_caches_result(self):
        f, _, c, _ = self._make_funcs()
        assert f(5) == 5
        assert f(5) == 5
        assert c[0] == 1

    def test_different_args_different_cache(self):
        f, _, c, _ = self._make_funcs()
        assert f(5) == 5
        assert f(10) == 10
        assert c[0] == 2

    def test_cache_expires(self):
        f, _, c, _ = self._make_funcs(ttl=0)
        assert f(5) == 5
        assert f(5) == 5
        assert c[0] == 2

    def test_different_functions_independent(self):
        fa, fb, ca, cb = self._make_funcs()
        fa(5)
        fa(5)
        fb(5)
        assert ca[0] == 1
        assert cb[0] == 1
