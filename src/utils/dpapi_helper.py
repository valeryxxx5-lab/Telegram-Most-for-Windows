import sys
import logging

logger = logging.getLogger("TelegramMost.DPAPI")

def protect_secret(secret: str) -> str:
    """
    Encrypts a string using Windows DPAPI.
    Adds a 'dpapi:' prefix.
    If not on Windows or empty, returns as is.
    On encryption failure, logs an error and returns "" to avoid plaintext secret exposure.
    """
    if not secret:
        return ""
    if sys.platform != "win32":
        return secret
        
    try:
        import ctypes
        import ctypes.wintypes
        import base64
        
        # DPAPI DATA_BLOB
        class DATA_BLOB(ctypes.Structure):
            _fields_ = [("cbData", ctypes.wintypes.DWORD),
                        ("pbData", ctypes.POINTER(ctypes.c_char))]

        crypt32 = ctypes.windll.crypt32
        kernel32 = ctypes.windll.kernel32
        kernel32.LocalFree.argtypes = [ctypes.wintypes.HLOCAL]
        kernel32.LocalFree.restype = ctypes.wintypes.HLOCAL
        
        # Encode string to bytes (UTF-16LE as standard in Windows)
        data = secret.encode("utf-16le")
        
        blob_in = DATA_BLOB()
        blob_in.cbData = len(data)
        blob_in.pbData = ctypes.cast(ctypes.c_char_p(data), ctypes.POINTER(ctypes.c_char))
        
        blob_out = DATA_BLOB()
        
        # CryptProtectData(
        #   pDataIn, szDataDescr, pOptionalEntropy, pvReserved, pPromptStruct, dwFlags, pDataOut
        # )
        # CRYPTPROTECT_UI_FORBIDDEN = 0x1
        if crypt32.CryptProtectData(ctypes.byref(blob_in), None, None, None, None, 0x1, ctypes.byref(blob_out)):
            try:
                encrypted_bytes = ctypes.string_at(blob_out.pbData, blob_out.cbData)
                # Free the allocated memory
                kernel32.LocalFree(blob_out.pbData)
                return "dpapi:" + base64.b64encode(encrypted_bytes).decode('ascii')
            except Exception as e:
                if blob_out.pbData:
                    kernel32.LocalFree(blob_out.pbData)
                logger.error(f"Failed to read DPAPI encrypted blob: {e}")
                return ""
        else:
            logger.error("CryptProtectData failed to protect secret.")
            return ""
    except Exception as e:
        logger.error(f"DPAPI encryption error: {e}")
        return ""

def unprotect_secret(encrypted: str) -> str:
    """
    Decrypts a string using Windows DPAPI.
    Expects the string to start with 'dpapi:'.
    If not on Windows or if an error occurs, returns empty string on failure (fail-closed).
    """
    if not encrypted:
        return ""
    if not encrypted.startswith("dpapi:"):
        return encrypted
        
    payload = encrypted[6:]
    
    if sys.platform != "win32":
        return payload
        
    try:
        import ctypes
        import ctypes.wintypes
        import base64
        
        class DATA_BLOB(ctypes.Structure):
            _fields_ = [("cbData", ctypes.wintypes.DWORD),
                        ("pbData", ctypes.POINTER(ctypes.c_char))]
                        
        crypt32 = ctypes.windll.crypt32
        kernel32 = ctypes.windll.kernel32
        kernel32.LocalFree.argtypes = [ctypes.wintypes.HLOCAL]
        kernel32.LocalFree.restype = ctypes.wintypes.HLOCAL
        
        try:
            encrypted_bytes = base64.b64decode(payload)
        except Exception as e:
            logger.error(f"Invalid base64 payload in protected secret: {e}")
            return ""
        
        blob_in = DATA_BLOB()
        blob_in.cbData = len(encrypted_bytes)
        blob_in.pbData = ctypes.cast(ctypes.c_char_p(encrypted_bytes), ctypes.POINTER(ctypes.c_char))
        
        blob_out = DATA_BLOB()
        
        # CryptUnprotectData(
        #   pDataIn, ppszDataDescr, pOptionalEntropy, pvReserved, pPromptStruct, dwFlags, pDataOut
        # )
        # CRYPTPROTECT_UI_FORBIDDEN = 0x1
        if crypt32.CryptUnprotectData(ctypes.byref(blob_in), None, None, None, None, 0x1, ctypes.byref(blob_out)):
            try:
                decrypted_bytes = ctypes.string_at(blob_out.pbData, blob_out.cbData)
                kernel32.LocalFree(blob_out.pbData)
                return decrypted_bytes.decode("utf-16le")
            except Exception as e:
                if blob_out.pbData:
                    kernel32.LocalFree(blob_out.pbData)
                logger.error(f"Failed to decode decrypted DPAPI payload: {e}")
                return ""
        else:
            logger.error("CryptUnprotectData failed to decrypt secret (fail-closed)")
            return ""
    except Exception as e:
        logger.error(f"DPAPI decryption error: {e}")
        return ""