"""Character-bounded chunks; token limits still depend on the model tokenizer."""
def chunks(body, size=600, overlap=100):
    if not 0 <= overlap < size:
        raise ValueError("Invalid chunk bounds")
    body = body.strip()
    start = 0
    while start < len(body):
        end = min(start + size, len(body))
        if end < len(body):
            boundary = body.rfind(" ", start + size // 2, end)
            if boundary > start + overlap:
                end = boundary
        yield body[start:end].strip()
        if end == len(body):
            break
        start = end - overlap

def chunk_documents(rows):
    for row in rows:
        for index, part in enumerate(chunks(row["body"])):
            yield dict(row, chunk_index=index, text=row["title"]+"\n"+part)
