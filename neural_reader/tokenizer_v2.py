import ast
import json
import re
from pathlib import Path
from collections import Counter

old = json.loads(
    Path("tokenizer_v1.json").read_text()
)

tokens = [bytes.fromhex(t) for t in old["tokens"]]
merges = [tuple(p) for p in old["merges"]]
old_size = len(tokens)

def split_text(text):
    return re.findall(r"\s+|\w+|[^\w\s]",text)

def merge(seq,pair,new_id):
    result = []
    i = 0
    while i < len(seq):
        if i+1 < len(seq) and (
            seq[i],seq[i+1]
        ) == pair:
            result.append(new_id)
            i += 2
        else:
            result.append(seq[i])
            i += 1
    return tuple(result)

def encode(text,rules):
    result = []
    for part in split_text(text):
        seq = tuple(part.encode("utf-8"))
        for i,pair in enumerate(rules):
            seq = merge(seq,pair,256+i)
        result.extend(seq)
    return result

texts = [
    Path("turkish_train.txt").read_text()
]

for filename,names in [
    ("language_v1.py",{"train"}),
    ("continual_v1.py",{"new_train"}),
    ("lesson8.py",{"lessons"}),
    ("lesson12.py",{"extra"})
]:
    tree = ast.parse(Path(filename).read_text())

    for node in tree.body:
        if isinstance(node,ast.Assign):
            if any(
                getattr(t,"id","") in names
                for t in node.targets
            ) and isinstance(node.value,ast.Constant):
                if isinstance(node.value.value,str):
                    texts.append(node.value.value)

corpus = "\n\n".join(texts)
before = len(encode(corpus,merges))

words = Counter(
    tuple(encode(part,merges))
    for part in split_text(corpus)
)

print("Eski sozluk:",old_size)
print("Egitim karakteri:",len(corpus))
print("Eski token sayisi:",before)

while len(tokens)<4096:
    pairs = Counter()

    for word,count in words.items():
        for pair in zip(word,word[1:]):
            pairs[pair] += count

    if not pairs:
        break

    pair,count = pairs.most_common(1)[0]

    if count<2:
        break

    new_id = len(tokens)
    tokens.append(tokens[pair[0]]+tokens[pair[1]])
    merges.append(pair)

    updated = Counter()

    for word,freq in words.items():
        updated[merge(word,pair,new_id)] += freq

    words = updated

    if new_id%100==0:
        print("Yeni sozluk:",len(tokens))

assert [t.hex() for t in tokens[:old_size]] == old["tokens"]
assert [list(p) for p in merges[:len(old["merges"])]] == old["merges"]

def decode(ids):
    return b"".join(tokens[i] for i in ids).decode("utf-8")

print("\n=== TOKENIZER SINAVI ===")

for group in ["train","validation","test"]:
    text = Path("turkish_"+group+".txt").read_text()

    previous = len(encode(
        text,[tuple(p) for p in old["merges"]]
    ))

    ids = encode(text,merges)
    assert decode(ids)==text

    print(group)
    print("Eski token:",previous)
    print("Yeni token:",len(ids))
    print("Azalma:",round(
        100*(1-len(ids)/previous),2
    ),"%")

for text in [
    "Merhaba Özhan! 🦅",
    "Mobilya boyacılığı sabır gerektirir.",
    "EagleAI kendi kendine öğrenebilir mi?",
    "Türkçe: çğıöşü ÇĞİÖŞÜ",
    "12345 + 67890",
    "  Bosluk\nkontrolu  ",
    ""
]:
    ids = encode(text,merges)
    assert decode(ids)==text
    print(repr(text),"OK",len(ids),"token")

model = {
    "version":2,
    "merges":[list(p) for p in merges],
    "tokens":[t.hex() for t in tokens]
}

Path("tokenizer_v2.json").write_text(
    json.dumps(model,ensure_ascii=False)
)

print("\nEski sozluk:",old_size)
print("Yeni sozluk:",len(tokens))
print("Eklenen token:",len(tokens)-old_size)
print("Eski token kimlikleri korundu.")
print("Sinir agi agirliklari degistirilmedi.")
print("TOKENIZER V2 BASARILI")
