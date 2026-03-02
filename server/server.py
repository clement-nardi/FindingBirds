from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from ultralytics import YOLO
from transformers import EfficientNetImageProcessor, EfficientNetForImageClassification
from PIL import Image
import torch
import cv2
import json
import os
import numpy as np
import secrets
from pydantic import BaseModel
import tempfile
import fcntl
from pathlib import Path

# ======================
# CONFIG
# ======================
MAPPING_FILE = "mapping_norway.json"

# ======================
# FASTAPI
# ======================
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ======================
# LOAD MODELS (1 seule fois)
# ======================
print("⏳ Chargement des modèles...")

with open(MAPPING_FILE, "r", encoding="utf-8") as f:
    norway_mapping = json.load(f)

yolo = YOLO("yolov8n.pt")

model_name = "dennisjooo/Birds-Classifier-EfficientNetB2"
processor = EfficientNetImageProcessor.from_pretrained(model_name)
model = EfficientNetForImageClassification.from_pretrained(model_name)
model.eval()
id2label = model.config.id2label

print("✅ Modèles chargés")

# ======================
# ANALYSE IMAGE
# ======================
def analyze_image(image_bytes):
    # Read image from bytes
    file_bytes = image_bytes.read() if hasattr(image_bytes, 'read') else image_bytes
    np_arr = np.frombuffer(file_bytes, np.uint8)
    img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    # Save to temp file for YOLO (YOLOv8 expects a path)
    import tempfile
    with tempfile.NamedTemporaryFile(suffix='.webp', delete=False) as tmp:
        cv2.imwrite(tmp.name, img)
        temp_path = tmp.name
    results = yolo(temp_path)[0]

    birds = []
    bird_id = 1

    for box in results.boxes:
        if yolo.names[int(box.cls[0])] != "bird":
            continue

        x1, y1, x2, y2 = map(int, box.xyxy[0])
        crop = img[y1:y2, x1:x2]

        if crop.size == 0:
            continue

        pil = Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
        inputs = processor(images=pil, return_tensors="pt")

        with torch.no_grad():
            logits = model(**inputs).logits
            idx = logits.argmax(-1).item()

        nom_precis = id2label[idx]
        nom_norvege = norway_mapping.get(nom_precis.upper(), "autre")

        birds.append({
            "id": bird_id,
            "precise_name": nom_precis,
            "name": nom_norvege,
            "bbox": [x1, y1, x2, y2]
        })

        cv2.rectangle(img, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv2.putText(
            img,
            nom_norvege,
            (x1, y1 - 5),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        bird_id += 1

    # Do not write a persistent result image for this personal project
    # (previously wrote `result.webp`). Image is kept in-memory only.

    with open("birds_detected.json", "w", encoding="utf-8") as f:
        json.dump(birds, f, indent=4, ensure_ascii=False)

    return birds


def safe_read_json(path):
    if not os.path.exists(path):
        return []
    try:
        with open(path, 'r', encoding='utf-8') as f:
            try:
                fcntl.flock(f, fcntl.LOCK_SH)
                try:
                    return json.load(f)
                except (json.JSONDecodeError, IOError):
                    return []
                finally:
                    fcntl.flock(f, fcntl.LOCK_UN)
            except IOError:
                return []
    except IOError:
        return []


def safe_write_json(path, data):
    dirpath = os.path.dirname(path) or '.'
    tmpname = None
    try:
        with tempfile.NamedTemporaryFile('w', delete=False, dir=dirpath, encoding='utf-8') as tmp:
            json.dump(data, tmp, indent=4, ensure_ascii=False)
            tmp.flush()
            os.fsync(tmp.fileno())
            tmpname = tmp.name
        # lock target then replace
        with open(path, 'a', encoding='utf-8') as target:
            fcntl.flock(target, fcntl.LOCK_EX)
            try:
                os.replace(tmpname, path)
            finally:
                fcntl.flock(target, fcntl.LOCK_UN)
    finally:
        if tmpname and os.path.exists(tmpname):
            try:
                os.remove(tmpname)
            except Exception:
                pass


def perform_check_user(group_id, user_id):
    """Return same structure as /api/check_user for reuse by other routes."""
    groups = safe_read_json('groups.json')
    if not groups:
        return {"connected": False}
    for group in groups:
        if isinstance(group, dict) and group.get("id") == group_id:
            if group.get("admin_id") == user_id:
                return {"connected": True, "role": "admin"}
            for user in group.get("users", []):
                if isinstance(user, dict) and user.get("id") == user_id:
                    return {"connected": True, "role": "user", "point": user.get("point", 0), "name": user.get("name")}
    return {"connected": False}

# ======================
# ROUTES
# ======================
@app.get("/api/")
def api_root():
    return {"status": "server running"}

from fastapi import Form

# Nouvelle version de /detect qui prend aussi user_id et group_id
@app.post("/api/detect")
async def detect_birds(
    file: UploadFile = File(...),
    user_id: int = Form(...),
    group_id: int = Form(...)
):
    birds = analyze_image(await file.read())

    # Ajout des espèces trouvées et points dans groups.json (sécurisé)
    groups_file = "groups.json"
    groups = safe_read_json(groups_file)

    # Trouver le groupe
    group = None
    for g in groups:
        if isinstance(g, dict) and g.get("id") == group_id:
            group = g
            break
    if not group:
        return {"success": False, "error": "groupe introuvable"}

    # Pour chaque utilisateur, species_found est propre à lui
    noms_detectes = set(bird["name"] for bird in birds)
    points_gagnes = 0
    nouvelles_especes = []
    user_total_points = None
    found_user = False
    for user in group.get("users", []):
        if user.get("id") == user_id:
            found_user = True
            if "species_found" not in user or not isinstance(user["species_found"], list):
                user["species_found"] = []
            for nom in noms_detectes:
                if nom not in user["species_found"]:
                    user["species_found"].append(nom)
                    nouvelles_especes.append(nom)
                    points_gagnes += 1
            user["point"] = user.get("point", 0) + points_gagnes
            user_total_points = user["point"]

    # if user not present on server anymore, ask client to run check_user (will cause it to clear local storage)
    if not found_user:
        return perform_check_user(group_id, user_id)

    # Sauvegarder (sécurisé)
    try:
        safe_write_json(groups_file, groups)
    except IOError:
        return {"success": False, "error": "erreur écriture groupe"}

    return {
        "success": True,
        "count": len(birds),
        "birds": birds,
        "nouvelles_especes": nouvelles_especes,
        "points_gagnes": points_gagnes,
        "total_points": user_total_points
    }

@app.post("/api/create_group")
def create_group():
    print("Creating group...")
    groups_file = "groups.json"
    groups = safe_read_json(groups_file)

    existing_group_ids = {g.get("id") for g in groups if isinstance(g, dict)}
    existing_user_ids = {u.get("id") for g in groups if isinstance(g, dict) for u in g.get("users", []) if isinstance(u, dict)}
    existing_admin_ids = {g.get("admin_id") for g in groups if isinstance(g, dict)}

    # generate a unique random id (3-digit)
    new_group_id = None
    for _ in range(1000):
        candidate = secrets.randbelow(900) + 100
        if candidate not in existing_group_ids:
            new_group_id = candidate
            break

    if new_group_id is None:
        return {"success": False, "error": "unable to generate unique group id"}

    # generate admin_id (3-digit) not colliding with existing ids
    new_admin_id = None
    for _ in range(1000):
        candidate = secrets.randbelow(900) + 100
        if candidate not in existing_user_ids and candidate not in existing_admin_ids:
            new_admin_id = candidate
            break

    if new_admin_id is None:
        return {"success": False, "error": "unable to generate unique admin id"}

    new_group = {"id": new_group_id, "admin_id": new_admin_id, "users": []}
    groups.append(new_group)

    try:
        safe_write_json(groups_file, groups)
    except IOError:
        return {"success": False, "error": "failed to write groups file"}

    return {"success": True, "id": new_group_id, "admin_id": new_admin_id}


class JoinRequest(BaseModel):
    group_id: int
    name: str


@app.post("/api/join_group")
def join_group(req: JoinRequest):
    groups_file = "groups.json"
    groups = safe_read_json(groups_file)

    # find target group
    target = None
    for g in groups:
        if isinstance(g, dict) and g.get("id") == req.group_id:
            target = g
            break

    if target is None:
        raise HTTPException(status_code=404, detail="group not found")

    # collect existing ids to avoid collisions
    existing_user_ids = {u.get("id") for gg in groups for u in gg.get("users", []) if isinstance(u, dict)}
    existing_admin_ids = {gg.get("admin_id") for gg in groups if isinstance(gg, dict)}

    # check duplicate name in target group (case-insensitive)
    target_users = target.get("users", []) or []
    normalized_new_name = (req.name or "").strip().lower()
    if normalized_new_name:
        for u in target_users:
            if isinstance(u, dict) and (u.get("name") or "").strip().lower() == normalized_new_name:
                return {"success": False, "error": "nom déjà utilisé"}

    new_user_id = None
    for _ in range(1000):
        candidate = secrets.randbelow(900) + 100
        if candidate not in existing_user_ids and candidate not in existing_admin_ids:
            new_user_id = candidate
            break

    if new_user_id is None:
        return {"success": False, "error": "unable to generate unique user id"}

    new_user = {"name": req.name, "id": new_user_id, "point": 0}
    if "users" not in target or not isinstance(target.get("users"), list):
        target["users"] = []
    target["users"].append(new_user)

    try:
        safe_write_json(groups_file, groups)
    except IOError:
        return {"success": False, "error": "failed to write groups file"}

    return {"success": True, "id": new_user_id}

class CheckUserRequest(BaseModel):
    group_id: int
    user_id: int


# Pour get_group_info
class GetGroupInfoRequest(BaseModel):
    group_id: int
    admin_id: int


# Route pour obtenir les infos du groupe (admin seulement)
@app.post("/api/get_group_info")
def get_group_info(req: GetGroupInfoRequest):
    groups_file = "groups.json"
    groups = safe_read_json(groups_file)
    if not groups:
        return {"success": False, "error": "groups file not found"}
    for group in groups:
        if isinstance(group, dict) and group.get("id") == req.group_id:
            if group.get("admin_id") == req.admin_id:
                # Ne pas renvoyer les ids des utilisateurs à l'admin
                users = []
                for u in group.get("users", []):
                    if isinstance(u, dict):
                        users.append({
                            "name": u.get("name"),
                            "point": u.get("point", 0)
                        })
                return {
                    "success": True,
                    "users": users,
                    "group_id": group.get("id"),
                }
            else:
                return {"success": False, "error": "not admin"}
    return {"success": False, "error": "group not found"}


# Route pour arrêter (supprimer) un groupe — seul l'admin peut le faire
class StopGroupRequest(BaseModel):
    group_id: int
    admin_id: int


@app.post("/api/stop_group")
def stop_group(req: StopGroupRequest):
    groups_file = "groups.json"
    groups = safe_read_json(groups_file)
    if not groups:
        return {"success": False, "error": "groups file not found"}

    target_idx = None
    target_group = None
    for idx, group in enumerate(groups):
        if isinstance(group, dict) and group.get("id") == req.group_id:
            target_idx = idx
            target_group = group
            break

    if target_group is None:
        return {"success": False, "error": "group not found"}

    if target_group.get("admin_id") != req.admin_id:
        return {"success": False, "error": "not admin"}

    # Récupérer la liste utilisateurs
    users = target_group.get("users", []) or []

    # Si pas d'utilisateurs, ne pas renvoyer de classement final
    if len(users) == 0:
        try:
            del groups[target_idx]
            safe_write_json(groups_file, groups)
        except IOError:
            return {"success": False, "error": "failed to delete group"}
        return {"success": True}

    # Calculer le classement par points (sanitiser avant renvoi)
    ranking = sorted(users, key=lambda u: u.get("point", 0), reverse=True)
    ranking_sanitized = []
    for u in ranking:
        if isinstance(u, dict):
            ranking_sanitized.append({
                "name": u.get("name"),
                "point": u.get("point", 0)
            })

    # Supprimer le groupe (sécurisé)
    try:
        del groups[target_idx]
        safe_write_json(groups_file, groups)
    except IOError:
        return {"success": False, "error": "failed to delete group"}

    return {"success": True, "ranking": ranking_sanitized}


# Route pour supprimer un utilisateur. Peut être appelée par l'utilisateur lui-même
# en fournissant `group_id` et `user_id`, ou par l'admin en fournissant
# `group_id`, `admin_id` et soit `target_user_id` soit `target_user_name`.
class DeleteUserRequest(BaseModel):
    group_id: int
    user_id: int = None
    admin_id: int = None
    target_user_id: int = None
    target_user_name: str = None


@app.post("/api/delete_user")
def delete_user(req: DeleteUserRequest):
    groups_file = "groups.json"
    groups = safe_read_json(groups_file)
    if not groups:
        # If the requester wanted to delete their own account, return check status
        if req.user_id is not None:
            return perform_check_user(req.group_id, req.user_id)
        return {"success": False, "error": "groups file not found"}

    # find group
    target_group = None
    for g in groups:
        if isinstance(g, dict) and g.get("id") == req.group_id:
            target_group = g
            break
    if target_group is None:
        # If self-deletion requested, return check status instead of error
        if req.user_id is not None:
            return perform_check_user(req.group_id, req.user_id)
        return {"success": False, "error": "group not found"}

    # If user_id provided -> user wants to delete themselves
    if req.user_id is not None:
        for idx, u in enumerate(target_group.get("users", []) or []):
            if isinstance(u, dict) and u.get("id") == req.user_id:
                del target_group["users"][idx]
                try:
                    safe_write_json(groups_file, groups)
                except IOError:
                    return {"success": False, "error": "failed to write groups file"}
                return {"success": True}
        # user already gone: return check_user result instead of error
        return perform_check_user(req.group_id, req.user_id)

    # Else if admin_id provided -> admin requests deletion
    if req.admin_id is not None:
        if target_group.get("admin_id") != req.admin_id:
            return {"success": False, "error": "not admin"}

        # find target by id if given
        if req.target_user_id is not None:
            for idx, u in enumerate(target_group.get("users", []) or []):
                if isinstance(u, dict) and u.get("id") == req.target_user_id:
                    del target_group["users"][idx]
                    try:
                        safe_write_json(groups_file, groups)
                    except IOError:
                        return {"success": False, "error": "failed to write groups file"}
                    return {"success": True}
            return {"success": False, "error": "target user not found"}

        # otherwise try to match by name (admin doesn't have ids)
        if req.target_user_name:
            for idx, u in enumerate(target_group.get("users", []) or []):
                if isinstance(u, dict) and u.get("name") == req.target_user_name:
                    del target_group["users"][idx]
                    try:
                        safe_write_json(groups_file, groups)
                    except IOError:
                        return {"success": False, "error": "failed to write groups file"}
                    return {"success": True}
            return {"success": False, "error": "target user not found"}

        return {"success": False, "error": "target not specified"}

    return {"success": False, "error": "invalid request"}

@app.post("/api/check_user")
def check_user(req: CheckUserRequest):
    return perform_check_user(req.group_id, req.user_id)


def resolve_web_dist_dir():
    server_dir = Path(__file__).resolve().parent
    candidates = [
        server_dir / "dist",
        server_dir.parent / "vue" / "dist",
    ]
    for candidate in candidates:
        if candidate.exists() and candidate.is_dir():
            return candidate
    return None


web_dist_dir = resolve_web_dist_dir()
if web_dist_dir:
    app.mount("/", StaticFiles(directory=str(web_dist_dir), html=True), name="frontend")