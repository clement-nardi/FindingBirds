import json

with open("labels.json", "r", encoding="utf-8") as f:
    labels = json.load(f)

labels = [l.upper() for l in labels]

# 🔑 Règles intelligentes Norvège
RULES = [
    (["ROBIN"], "Rouge-gorge / Robin"),
    (["BLACKBIRD"], "Merle noir / Blackbird"),
    (["THRUSH"], "Grive / Thrush"),
    (["TIT"], "Mésange / Tit"),
    (["SPARROW"], "Moineau / Sparrow"),
    (["FINCH"], "Pinson / Finch"),
    (["BULLFINCH"], "Bouvreuil / Bullfinch"),
    (["REDPOLL"], "Sizerin / Redpoll"),
    (["GULL"], "Goéland / Gull"),
    (["PUFFIN"], "Macareux / Puffin"),
    (["GUILLEMOT"], "Guillemot / Guillemot"),
    (["RAZORBILL"], "Petit pingouin / Razorbill"),
    (["EIDER"], "Eider / Eider"),
    (["DUCK"], "Canard / Duck"),
    (["SWAN"], "Cygne / Swan"),
    (["GOOSE"], "Oie / Goose"),
    (["EAGLE"], "Aigle / Eagle"),
    (["FALCON"], "Faucon / Falcon"),
    (["HAWK"], "Faucon / Hawk"),
    (["BUZZARD"], "Buse / Buzzard"),
    (["OWL"], "Chouette / Owl"),
    (["CRANE"], "Grue / Crane"),
    (["PTARMIGAN", "GROUSE"], "Lagopède - Tétras / Ptarmigan - Grouse"),
    (["WOODPECKER"], "Pic / Woodpecker"),
    (["WAGTAIL"], "Bergeronnette / Wagtail"),
    (["PIGEON", "DOVE"], "Pigeon / Pigeon / Dove"),
    (["PIE"], "Pie / Magpie"),
    (["HERON"], "Héron / Heron"),
    (["CORMORANT"], "Cormoran / Cormorant"),
    (["SNIPE", "SANDPIPER"], "Bécassine - Chevalier / Snipe - Sandpiper"),
    (["LAPWING"], "Vanneau / Lapwing"),
    (["PHEASANT", "FAISAN"], "Faisan / Pheasant"),
    (["FLAMINGO", "FLAMANT", "FLAMANT ROSE"], "Flamant rose / Flamingo"),
    (["CHICKEN", "HEN", "ROOSTER", "POULE", "POULET"], "Poule / Chicken"),
]


mapping = {}
reste = []

for label in labels:
    found = False
    for keywords, result in RULES:
        if any(k in label for k in keywords):
            mapping[label] = result
            found = True
            break

    if not found:
        reste.append(label)

with open("mapping_norway.json", "w", encoding="utf-8") as f:
    json.dump(mapping, f, indent=4, ensure_ascii=False)

with open("reste.json", "w", encoding="utf-8") as f:
    json.dump(reste, f, indent=4, ensure_ascii=False)

print(f"✔ Mappés : {len(mapping)}")
print(f"⚠ Non mappés : {len(reste)}")
