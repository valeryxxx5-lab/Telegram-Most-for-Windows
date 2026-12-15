"""
Single Instance protection mechanism for Telegram Most.
Prevents duplicate application instances using Windows Named Mutex and file lock.
Signals or brings existing window to foreground on duplicate launch attempt.
"""

import os
import sys
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger("TelegramMost.SingleInstance")

MUTEX_NAME = "Local\\TelegramMost_App_Instance_Mutex_2026"

class SingleInstance:
    """Ensures only one application instance runs at a time."""

    def __init__(self, lock_dir: Optional[str] = None, mutex_name: str = MUTEX_NAME):
        self.mutex_name = mutex_name
        self.mutex_handle = None
        self.lock_file_path: Optional[Path] = None
        self.lock_file_fd = None
        self.is_primary = False

        if lock_dir:
            self.lock_dir = Path(lock_dir)
        elif sys.platform == "win32":
            localappdata = os.environ.get("LOCALAPPDATA", os.path.expanduser("~\\AppData\\Local"))
            self.lock_dir = Path(localappdata) / "TelegramMost"
        else:
            override = os.environ.get("TELEGRAM_MOST_DATA_DIR")
            if override:
                self.lock_dir = Path(override)
            else:
                self.lock_dir = Path.home() / ".telegram_most"

        self.lock_dir.mkdir(parents=True, exist_ok=True)
        self.lock_file_path = self.lock_dir / "app.lock"

    def acquire(self) -> bool:
        """
        Attempts to acquire single instance ownership.
        Returns True if this is the only instance, False if another instance is already running.
        """
        # Step 1: Windows Mutex check (if on Windows)
        if sys.platform == "win32":
            try:
                import ctypes
                from ctypes import wintypes

                kernel32 = ctypes.windll.kernel32
                ERROR_ALREADY_EXISTS = 183

                kernel32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
                kernel32.CreateMutexW.restype = wintypes.HANDLE

                handle = kernel32.CreateMutexW(None, True, self.mutex_name)
                last_error = kernel32.GetLastError()

                if not handle:
                    logger.error(f"Failed to create Windows Named Mutex. Error code: {last_error}")
                    return False
                    
                if last_error == ERROR_ALREADY_EXISTS:
                    logger.warning(f"Named Mutex '{self.mutex_name}' already exists.")
                    self.activate_existing_window()
                    try:
                        kernel32.CloseHandle(handle)
                    except Exception:
                        pass
                    return False

                self.mutex_handle = handle
            except Exception as e:
                logger.warning(f"Could not initialize Windows Named Mutex: {e}")

        # Step 2: File lock check (Cross-platform + secondary guard)
        try:
            self.lock_file_fd = open(self.lock_file_path, "a+b")
            self.lock_file_fd.seek(0)

            if sys.platform == "win32":
                import msvcrt
                try:
                    msvcrt.locking(self.lock_file_fd.fileno(), msvcrt.LK_NBLCK, 1)
                except (IOError, OSError):
                    logger.warning(f"Lock file {self.lock_file_path} is locked by another process.")
                    self.activate_existing_window()
                    self._cleanup_on_acquire_failure()
                    return False
            else:
                import fcntl
                try:
                    fcntl.flock(self.lock_file_fd.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                except (IOError, OSError):
                    logger.warning(f"Lock file {self.lock_file_path} is locked by another process.")
                    self._cleanup_on_acquire_failure()
                    return False

            # Write current PID into lock file
            self.lock_file_fd.truncate(0)
            self.lock_file_fd.write(f"{os.getpid()}\n".encode("utf-8"))
            self.lock_file_fd.flush()

            self.is_primary = True
            logger.info(f"SingleInstance acquired successfully (PID: {os.getpid()}).")
            return True

        except Exception as e:
            logger.error(f"Error locking single instance file: {e}")
            self._cleanup_on_acquire_failure()
            return False

    def _cleanup_on_acquire_failure(self) -> None:
        """Closes any open handles if acquire fails partway."""
        if self.lock_file_fd:
            try:
                self.lock_file_fd.close()
            except Exception:
                pass
            self.lock_file_fd = None
        if self.mutex_handle:
            try:
                import ctypes
                ctypes.windll.kernel32.CloseHandle(self.mutex_handle)
            except Exception:
                pass
            self.mutex_handle = None

    def activate_existing_window(self, window_title_prefix: str = "Telegram Most") -> None:
        """Brings existing window of Telegram Most to front if running on Windows."""
        if sys.platform != "win32":
            return
        try:
            import ctypes
            user32 = ctypes.windll.user32
            
            # First try exact match
            hwnd = user32.FindWindowW(None, window_title_prefix)
            if not hwnd:
                # Enum windows to find window whose title starts with prefix
                WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
                found_hwnd = ctypes.c_void_p(0)

                def enum_windows_callback(handle, extra):
                    length = user32.GetWindowTextLengthW(handle)
                    if length > 0:
                        buff = ctypes.create_unicode_buffer(length + 1)
                        user32.GetWindowTextW(handle, buff, length + 1)
                        if buff.value.startswith(window_title_prefix):
                            found_hwnd.value = handle
                            return False  # stop enumeration
                    return True

                user32.EnumWindows(WNDENUMPROC(enum_windows_callback), 0)
                hwnd = found_hwnd.value

            if hwnd:
                SW_RESTORE = 9
                user32.ShowWindow(hwnd, SW_RESTORE)
                user32.SetForegroundWindow(hwnd)
                logger.info(f"Existing window matching '{window_title_prefix}' brought to foreground.")
        except Exception as e:
            logger.warning(f"Could not activate existing window: {e}")

    def release(self) -> None:
        """Releases the lock file and Windows Mutex."""
        if not self.is_primary:
            return

        if self.lock_file_fd:
            try:
                if sys.platform == "win32":
                    import msvcrt
                    self.lock_file_fd.seek(0)
                    try:
                        msvcrt.locking(self.lock_file_fd.fileno(), msvcrt.LK_UNLCK, 1)
                    except Exception:
                        pass
                else:
                    import fcntl
                    try:
                        fcntl.flock(self.lock_file_fd.fileno(), fcntl.LOCK_UN)
                    except Exception:
                        pass
                self.lock_file_fd.close()
            except Exception as e:
                logger.warning(f"Error closing lock file: {e}")
            self.lock_file_fd = None

        if self.mutex_handle and sys.platform == "win32":
            try:
                import ctypes
                ctypes.windll.kernel32.CloseHandle(self.mutex_handle)
            except Exception:
                pass
            self.mutex_handle = None

        self.is_primary = False
        logger.info("SingleInstance released.")

    def __enter__(self):
        if not self.acquire():
            raise RuntimeError("Another instance of Telegram Most is already running.")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.release()
