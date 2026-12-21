"""GoF Singleton (Одинак).

Метаклас гарантує, що клас матиме лише один екземпляр у межах процесу.
Використовується для Settings (конфігурація), Database (пул з'єднань)
та EventBus (шина подій).
"""
from threading import RLock


class SingletonMeta(type):
    _instances: dict = {}
    _lock: RLock = RLock()  # реентерабельний: один синглтон може створювати інший

    def __call__(cls, *args, **kwargs):
        # Подвійна перевірка під блокуванням робить реалізацію потокобезпечною
        if cls not in cls._instances:
            with cls._lock:
                if cls not in cls._instances:
                    cls._instances[cls] = super().__call__(*args, **kwargs)
        return cls._instances[cls]

    @classmethod
    def reset(mcs, cls=None) -> None:
        """Скидання екземплярів (потрібне лише для тестів)."""
        if cls is None:
            mcs._instances.clear()
        else:
            mcs._instances.pop(cls, None)
