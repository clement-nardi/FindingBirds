import json
from collections import defaultdict, Counter

# Charger le mapping
with open("mapping_norway.json", "r", encoding="utf-8") as f:
    mapping = json.load(f)

print("=== Vérification du mapping ===\n")

# -------------------------
# 1. Vérifier doublons de labels
# -------------------------

labels = list(mapping.keys())
label_counts = Counter(labels)

duplicate_labels = [label for label, count in label_counts.items() if count > 1]

if duplicate_labels:
    print("❌ Doublons de labels trouvés :")
    for label in duplicate_labels:
        print(f"  {label}")
else:
    print("✔ Aucun doublon de label")


# -------------------------
# 2. Vérifier valeurs identiques (normal)
# -------------------------

reverse_map = defaultdict(list)

for label, value in mapping.items():
    reverse_map[value].append(label)

duplicates_values = {
    value: labels for value, labels in reverse_map.items() if len(labels) > 1
}

print("\n=== Espèces avec plusieurs labels ===")

print(f"\nTotal espèces avec variantes : {len(duplicates_values)}")


# -------------------------
# 3. Vérifier conflits potentiels
# (ex: même label avec espaces ou typo)
# -------------------------

normalized = defaultdict(list)

for label in mapping:
    key = label.strip().upper()
    normalized[key].append(label)

conflicts = {
    k: v for k, v in normalized.items() if len(v) > 1
}

if conflicts:
    print("\n⚠ Conflits potentiels :")
    for k, v in conflicts.items():
        print(k, "=>", v)
else:
    print("\n✔ Aucun conflit de normalisation")


# -------------------------
# 4. Stats générales
# -------------------------

print("\n=== Stats ===")
print("Total labels :", len(mapping))
print("Total espèces uniques :", len(set(mapping.values())))
import re

# Charger reste.json
with open("reste.json", "r", encoding="utf-8") as f:
    reste = json.load(f)

# Découper les labels en "mots" (par espace, tiret, slash)
all_words = []
for label in reste:
    words = re.split(r"[\s\-\/]", label.upper())
    all_words.extend(words)

# Compter les mots qui apparaissent plusieurs fois
word_counts = Counter(all_words)

# Filtrer pour les mots qui apparaissent plus de 2 fois (ajuster si nécessaire)
common_words = {word: count for word, count in word_counts.items() if count > 2}

print("=== Mots clés fréquents dans reste.json ===")
for word, count in sorted(common_words.items(), key=lambda x: -x[1]):
    print(f"{word} : {count} fois")

# Suggestion : créer des règles génériques pour ces mots clés
print("\n✅ Idée : ajouter une règle générique par mot clé si possible")