"""Convert display formatting to prose immediately before synthesis."""
import re


def spoken_text(text: str) -> str:
    # Keep link labels, without reading Markdown syntax or destinations.
    text = re.sub(r'!?\[([^\]]+)\]\([^\n)]+\)', r'\1', text)
    text = re.sub(r'(?m)^\s*```[^\n]*$', '', text)
    text = re.sub(r'(?m)^\s*(?:#{1,6}\s+|>\s*)', '', text)
    text = re.sub(r'(?m)^\s*(?:[-+*•]\s+|\d+[.)]\s+)', '', text)
    text = re.sub(r'(?m)^\s*[-*_]{3,}\s*$', '', text)
    text = re.sub(r'[*`~]', '', text)
    text = re.sub(r'(?<!\w)_|_(?!\w)', '', text)
    # Retain meaningful hyphens (ESP-32, negative numbers) and numeric
    # colons (times/ratios); prose separators become normal pauses.
    text = re.sub(r'(?<!\d):|:(?!\d)', ',', text)
    text = re.sub(r'\s+[-–—]\s+|[–—]', ', ', text)
    text = re.sub(r'\s+([,.;!?])', r'\1', text)
    text = re.sub(r',\s*([,.;!?])', r'\1', text)
    return ' '.join(text.split()).strip(' ,')
