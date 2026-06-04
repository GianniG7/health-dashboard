import streamlit as st
from datetime import datetime, timedelta

_cache_id_counter = 0


def ttl_cache(max_age_minutes: int = 15):
    def decorator(func):
        global _cache_id_counter
        _cache_id_counter += 1
        func_id = _cache_id_counter

        def wrapper(*args, **kwargs):
            cache_key = f"ttlcache_{func_id}_{hash(str(args) + str(kwargs))}"
            now = datetime.now()
            cached = st.session_state.get(cache_key)
            if cached is not None:
                result, timestamp = cached
                if (now - timestamp) < timedelta(minutes=max_age_minutes):
                    return result
            result = func(*args, **kwargs)
            st.session_state[cache_key] = (result, now)
            return result
        return wrapper
    return decorator
