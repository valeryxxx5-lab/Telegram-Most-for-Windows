import re
from typing import List

def split_telegram_message(text: str, max_chunk_size: int = 4000) -> List[str]:
    """
    Splits a long text message into chunks suitable for Telegram API.
    Preserves Markdown code fences (```) across chunks if they are split.
    
    Priority for splitting:
    1. Double newline (\\n\\n)
    2. Single newline (\\n)
    3. Space ( )
    4. Hard slice
    """
    if not text:
        return []
        
    if len(text) <= max_chunk_size:
        return [text]

    chunks = []
    remaining = text
    in_code = False
    
    while remaining:
        # Buffer space for adding closing/opening code block markers
        # closing takes at most 4 chars ("\n```"), opening takes 4 ("```\n")
        # We need to make sure the extracted chunk + closing <= max_chunk_size
        search_limit = max(1, max_chunk_size - 4)
        
        # If the remaining part is short enough to not need splitting (and we are not in code that needs closing)
        if len(remaining) <= max_chunk_size and not in_code:
            # We must verify that it doesn't leave us in a code block if we don't have remaining,
            # but if it fits, we just append it.
            # Wait, if `in_code` is False, and remaining fits, we can just take it.
            # But what if remaining itself introduces a code block that isn't closed?
            # It's fine, it fits in one message anyway.
            chunks.append(remaining)
            break
            
        # Get candidate
        candidate = remaining[:search_limit]
        
        # Determine split point
        split_at = -1
        idx = candidate.rfind("\n\n")
        if idx != -1:
            split_at = idx + 2
        else:
            idx = candidate.rfind("\n")
            if idx != -1:
                split_at = idx + 1
            else:
                idx = candidate.rfind(" ")
                if idx != -1:
                    split_at = idx + 1
                else:
                    split_at = search_limit
                    
        if len(remaining) <= search_limit:
            split_at = len(remaining)
            
        chunk_text = remaining[:split_at]
        remaining = remaining[split_at:]
        
        # Calculate code block state in this chunk
        code_fences = chunk_text.count("```")
        will_be_in_code = in_code ^ (code_fences % 2 != 0)
        
        if will_be_in_code and remaining:
            # We need to close the code block in this chunk
            if not chunk_text.endswith("\n"):
                chunk_text += "\n"
            chunk_text += "```"
            # And open it in the next chunk
            remaining = "```\n" + remaining
            
        chunks.append(chunk_text)
        in_code = will_be_in_code
        
    return chunks