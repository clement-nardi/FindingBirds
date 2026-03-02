import json

with open("labels.json", "r", encoding="utf-8") as f:
    labels = json.load(f)

labels = [l.upper() for l in labels]

# 🔑 Règles intelligentes Norvège (étendu)
RULES = [

    # PASSEREAUX
    (["ROBIN"], "Rouge-gorge / Robin"),
    (["BLACKBIRD"], "Merle noir / Blackbird"),
    (["THRUSH", "FIELDFARE", "REDWING"], "Grive / Thrush"),
    (["TIT", "CHICKADEE"], "Mésange / Tit"),
    (["SPARROW"], "Moineau / Sparrow"),
    (["FINCH", "CHAFFINCH"], "Pinson / Finch"),
    (["BULLFINCH"], "Bouvreuil / Bullfinch"),
    (["REDPOLL"], "Sizerin / Redpoll"),
    (["BUNTING"], "Bruant / Bunting"),
    (["WAGTAIL"], "Bergeronnette / Wagtail"),
    (["STARLING"], "Étourneau / Starling"),
    (["LARK"], "Alouette / Lark"),

    # CORVIDÉS
    (["CROW"], "Corneille / Crow"),
    (["RAVEN"], "Corbeau / Raven"),
    (["JACKDAW"], "Choucas / Jackdaw"),
    (["JAY"], "Geai / Jay"),
    (["MAGPIE", "PIE"], "Pie / Magpie"),

    # RAPACES
    (["EAGLE"], "Aigle / Eagle"),
    (["WHITE-TAILED EAGLE"], "Pygargue à queue blanche / White-tailed eagle"),
    (["GOLDEN EAGLE"], "Aigle royal / Golden eagle"),
    (["FALCON"], "Faucon / Falcon"),
    (["KESTREL"], "Faucon crécerelle / Kestrel"),
    (["HAWK"], "Épervier / Hawk"),
    (["BUZZARD"], "Buse / Buzzard"),
    (["OSPREY"], "Balbuzard / Osprey"),

    # HIBOUX
    (["OWL"], "Chouette / Hibou / Owl"),

    # OISEAUX MARINS
    (["GULL"], "Goéland / Gull"),
    (["KITTIWAKE"], "Mouette tridactyle / Kittiwake"),
    (["PUFFIN"], "Macareux / Puffin"),
    (["GUILLEMOT"], "Guillemot / Guillemot"),
    (["RAZORBILL"], "Petit pingouin / Razorbill"),
    (["AUK"], "Pingouin / Auk"),
    (["CORMORANT"], "Cormoran / Cormorant"),
    (["GANNET"], "Fou de Bassan / Gannet"),

    # OISEAUX AQUATIQUES
    (["DUCK"], "Canard / Duck"),
    (["EIDER"], "Eider / Eider"),
    (["SWAN"], "Cygne / Swan"),
    (["GOOSE"], "Oie / Goose"),
    (["HERON"], "Héron / Heron"),
    (["CRANE"], "Grue / Crane"),
    (["LOON", "DIVER"], "Plongeon / Loon"),
    (["GREBE"], "Grèbe / Grebe"),

    # LIMICOLES
    (["SNIPE"], "Bécassine / Snipe"),
    (["SANDPIPER"], "Chevalier / Sandpiper"),
    (["CURLEW"], "Courlis / Curlew"),
    (["LAPWING"], "Vanneau / Lapwing"),
    (["PLOVER"], "Pluvier / Plover"),

    # GALLIFORMES NORDIQUES
    (["PTARMIGAN"], "Lagopède / Ptarmigan"),
    (["GROUSE"], "Tétras / Grouse"),
    (["CAPERCAILLIE"], "Grand tétras / Capercaillie"),
    (["BLACK GROUSE"], "Tétras lyre / Black grouse"),

    # FORET
    (["WOODPECKER"], "Pic / Woodpecker"),

    # URBAINS
    (["PIGEON"], "Pigeon / Pigeon"),
    (["DOVE"], "Tourterelle / Dove"),

    # DOMESTIQUES (au cas où dataset mixte)
    (["PHEASANT"], "Faisan / Pheasant"),
    (["CHICKEN", "HEN", "ROOSTER"], "Poule / Chicken"),
    # --- PASSEREAUX NORDIQUES IMPORTANTS ---
(["WILLOW WARBLER", "CHIFFCHAFF", "PHYLLOSCOPUS", "WARBLER"],
 "Pouillot / Warbler"),

(["DUNNOCK", "HEDGE ACCENTOR"],
 "Accenteur mouchet / Dunnock"),

(["WREN", "TROGLODYTES"],
 "Troglodyte mignon / Wren"),

(["NUTHATCH", "SITTA"],
 "Sittelle torchepot / Nuthatch"),

(["TREECREEPER", "CERTHIA"],
 "Grimpereau / Treecreeper"),

(["REDSTART", "PHOENICURUS"],
 "Rougequeue / Redstart"),

(["WHITETHROAT", "SYLVIA"],
 "Fauvette / Whitethroat"),

(["PIED FLYCATCHER", "FLYCATCHER", "FICEDULA"],
 "Gobemouche / Flycatcher"),

(["MEADOW PIPIT", "PIPIT", "ANTHUS"],
 "Pipit / Pipit"),

(["YELLOWHAMMER", "REED BUNTING", "LAPLAND BUNTING", "SNOW BUNTING"],
 "Bruant / Bunting"),

(["GOLDCREST", "FIRECREST", "REGULUS"],
 "Roitelet / Goldcrest"),

(["FIELDFARE", "REDWING"],
 "Grive nordique / Thrush"),


# --- OISEAUX MARINS NORVÈGE ---
(["FULMAR", "FULMARUS"],
 "Fulmar boréal / Fulmar"),

(["TERN", "STERNA"],
 "Sterne / Tern"),

(["SKUA", "JAEGER", "STEROCORARIUS"],
 "Labbe / Skua"),

(["AUK"],
 "Pingouin / Auk"),

(["KITTIWAKE"],
 "Mouette tridactyle / Kittiwake"),

(["GANNET", "MORUS"],
 "Fou de Bassan / Gannet"),

(["SHEARWATER", "PUFFINUS"],
 "Puffin / Shearwater"),


# --- CANARDS ET AQUATIQUES ---
(["WIGEON"],
 "Canard siffleur / Wigeon"),

(["PINTAIL"],
 "Canard pilet / Pintail"),

(["SHOVELER"],
 "Canard souchet / Shoveler"),

(["TEAL"],
 "Sarcelle / Teal"),

(["GOLDENEYE"],
 "Garrot à oeil d'or / Goldeneye"),

(["MERGANSER", "MERGUS"],
 "Harle / Merganser"),

(["SCOTER", "MELANITTA"],
 "Macreuse / Scoter"),

(["LOON", "DIVER", "GAVIA"],
 "Plongeon / Loon"),

(["GREBE", "PODICEPS"],
 "Grèbe / Grebe"),


# --- RAPACES SUPPLÉMENTAIRES ---
(["HARRIER", "CIRCUS"],
 "Busard / Harrier"),

(["OWLS", "STRIX", "BUBO", "Aegolius", "SURNIA"],
 "Chouette / Hibou / Owl"),


# --- GALLIFORMES NORDIQUES ---
(["CAPERCAILLIE"],
 "Grand tétras / Capercaillie"),

(["BLACK GROUSE"],
 "Tétras lyre / Black grouse"),

(["HAZEL GROUSE"],
 "Gélinotte / Hazel grouse"),


# --- LIMICOLES NORVÈGE ---
(["CURLEW", "NUMENIUS"],
 "Courlis / Curlew"),

(["WOODCOCK", "SCOLOPAX"],
 "Bécasse / Woodcock"),

(["RUFF", "CALIDRIS"],
 "Combattant / Ruff"),

(["OYSTERCATCHER", "HAEMATOPUS"],
 "Huîtrier pie / Oystercatcher"),


# --- TRÈS COMMUN MAIS SOUVENT OUBLIÉ ---
(["STARLING", "STURNUS"],
 "Étourneau sansonnet / Starling"),

(["SWALLOW", "HIRUNDO"],
 "Hirondelle / Swallow"),

(["HOUSE MARTIN", "DELICHON"],
 "Hirondelle de fenêtre / Martin"),

(["SAND MARTIN", "RIPARIA"],
 "Hirondelle de rivage / Martin"),

(["LARK", "ALAUDIDAE"],
 "Alouette / Lark"),
(["KINGFISHER"], "Martin-pêcheur / Kingfisher"),
(["PARTRIDGE", "QUAIL"], "Perdrix / Partridge / Quail"),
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