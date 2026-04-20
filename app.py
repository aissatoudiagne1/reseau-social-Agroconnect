from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from pymongo import MongoClient
from bson import ObjectId
from bson.json_util import dumps
import json
from datetime import datetime
import random
from faker import Faker

app = Flask(__name__)
app.secret_key = "agroconnect_secret_2024"
fake = Faker('fr_FR')

client = MongoClient("mongodb://localhost:27017/")
db = client["agroconnect"]
utilisateurs = db["utilisateurs"]
publications = db["publications"]
communautes = db["communautes"]

REGIONS = ["Dakar","Thiès","Saint-Louis","Ziguinchor","Kaolack","Diourbel","Tambacounda","Kolda","Fatick","Kaffrine"]
CULTURES = ["Mil","Arachide","Riz","Maïs","Coton","Sorgho","Niébé","Sésame","Pastèque","Tomate"]
TAGS_LIST = ["irrigation","semences","engrais","récolte","élevage","maraîchage","exportation","météo","marché","technologie"]
AVATARS = ["🌾","🌻","🌽","🥜","🍅","🌿","🐄","🐑","🌱","🍃"]

def serialize(obj):
    return json.loads(dumps(obj))

def init_db():
    if utilisateurs.count_documents({}) == 0:
        NOMS_SN = [
            ("Amadou Diallo", "amadou_farm"),
            ("Fatou Ndiaye", "fatou_agrotech"),
            ("Moussa Sow", "moussa_kaolack"),
            ("Aïcha Diop", "aicha_cultures"),
            ("Ibrahima Fall", "ibou_eleveur"),
            ("Mariama Ba", "mariama_jardins"),
            ("Ousmane Sarr", "ousmane_sahel"),
            ("Rokhaya Faye", "rokhaya_bio"),
            ("Cheikh Mbaye", "cheikh_irrigation"),
            ("Awa Cissé", "awa_maraich"),
        ]
        users = []
        for i in range(10):
            nom, pseudo = NOMS_SN[i]
            u = {
                "pseudo": pseudo,
                "nom": nom,
                "region": random.choice(REGIONS),
                "type_culture": random.choice(CULTURES),
                "bio": fake.sentence(nb_words=10),
                "avatar": AVATARS[i],
                "followers": [],
                "following": [],
                "date_inscription": datetime.now(),
                "cover_color": random.choice(["#2d6a4f","#1b4332","#40916c","#52b788","#1d3557","#457b9d","#6b4226","#a67c52"])
            }
            users.append(u)
        result = utilisateurs.insert_many(users)
        ids = result.inserted_ids
        for uid in ids:
            nb = random.randint(1, 4)
            follows = random.sample([i for i in ids if i != uid], nb)
            utilisateurs.update_one({"_id": uid}, {"$set": {"following": follows}})
            for fid in follows:
                utilisateurs.update_one({"_id": fid}, {"$push": {"followers": uid}})
        contenu_exemples = [
            "Belle récolte ce matin ! Les pluies ont été généreuses cette saison. 🌧️",
            "Nouveau système d'irrigation installé. Économie d'eau remarquable !",
            "Qui connaît un bon fournisseur de semences certifiées à Kaolack ?",
            "Marché de Thiès demain matin. J'amène 200 kg d'arachides fraîches.",
            "Mon troupeau de moutons se porte à merveille après la vaccination. 🐑",
            "Technique de compostage naturel partagée par un voisin — révolutionnaire !",
            "Alerte météo : risque de sécheresse à Diourbel. Préparez vos réserves d'eau.",
            "Premier partenariat avec un exportateur européen. Très fier ! 🌍",
            "Conseil : associez le niébé avec le sorgho pour enrichir votre sol.",
            "Rendement x3 pour mes serres tomates cette année ! 🍅",
        ]
        all_users = list(utilisateurs.find())
        for i, c in enumerate(contenu_exemples):
            auteur = all_users[i % len(all_users)]
            pub = {
                "auteur_id": auteur["_id"],
                "auteur_pseudo": auteur["pseudo"],
                "auteur_avatar": auteur["avatar"],
                "contenu": c,
                "tags": random.sample(TAGS_LIST, random.randint(1,3)),
                "likes": random.sample([u["_id"] for u in all_users], random.randint(0,5)),
                "commentaires": [],
                "date": datetime(2024, random.randint(1,12), random.randint(1,28))
            }
            publications.insert_one(pub)

    if communautes.count_documents({}) == 0:
        comms = [
            {"nom":"Irrigateurs du Sahel","description":"Techniques d'irrigation adaptées au climat sahélien.","emoji":"💧","membres":[],"tags":["irrigation"]},
            {"nom":"Éleveurs Sénégalais","description":"Communauté des éleveurs de bovins, ovins et caprins.","emoji":"🐄","membres":[],"tags":["élevage"]},
            {"nom":"Marché Agro Export","description":"Connexion entre producteurs et marchés internationaux.","emoji":"🌍","membres":[],"tags":["exportation"]},
            {"nom":"Agriculture Bio","description":"Pratiques agroécologiques et agriculture durable.","emoji":"🌿","membres":[],"tags":["bio"]},
        ]
        communautes.insert_many(comms)

init_db()

@app.route("/")
def index():
    if "user_id" not in session:
        return redirect(url_for("login"))
    return redirect(url_for("home"))

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        pseudo = request.form.get("pseudo","").strip()
        u = utilisateurs.find_one({"pseudo": pseudo})
        if u:
            session["user_id"] = str(u["_id"])
            session["pseudo"] = u["pseudo"]
            return redirect(url_for("home"))
        return render_template("login.html", error="Pseudo introuvable. Choisissez un pseudo dans la liste.")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/home")
def home():
    if "user_id" not in session:
        return redirect(url_for("login"))
    me = utilisateurs.find_one({"_id": ObjectId(session["user_id"])})
    return render_template("home.html", me=serialize(me))

# ===== API UTILISATEURS =====
@app.route("/api/utilisateurs")
def api_utilisateurs():
    users = list(utilisateurs.find())
    result = []
    for u in users:
        result.append({
            "_id": str(u["_id"]),
            "pseudo": u["pseudo"],
            "nom": u["nom"],
            "region": u["region"],
            "type_culture": u["type_culture"],
            "avatar": u["avatar"],
            "bio": u.get("bio",""),
            "nb_followers": len(u.get("followers",[])),
            "nb_following": len(u.get("following",[]))
        })
    return jsonify(result)

@app.route("/api/me")
def api_me():
    if "user_id" not in session:
        return jsonify({"error": "Non connecté"}), 401
    me = utilisateurs.find_one({"_id": ObjectId(session["user_id"])})
    if not me:
        return jsonify({"error": "Utilisateur introuvable"}), 401
    return jsonify({
        "_id": str(me["_id"]),
        "pseudo": me["pseudo"],
        "nom": me["nom"],
        "region": me["region"],
        "type_culture": me["type_culture"],
        "avatar": me["avatar"],
        "bio": me.get("bio",""),
        "cover_color": me.get("cover_color","#2d6a4f"),
        "nb_followers": len(me.get("followers",[])),
        "nb_following": len(me.get("following",[]))
    })

@app.route("/api/profil/<user_id>")
def api_profil(user_id):
    u = utilisateurs.find_one({"_id": ObjectId(user_id)})
    if not u:
        return jsonify({"error": "Introuvable"}), 404
    me_id = session.get("user_id")
    is_following = False
    if me_id:
        me = utilisateurs.find_one({"_id": ObjectId(me_id)})
        if me:
            is_following = ObjectId(user_id) in me.get("following",[])
    return jsonify({
        "_id": str(u["_id"]),
        "pseudo": u["pseudo"],
        "nom": u["nom"],
        "region": u["region"],
        "type_culture": u["type_culture"],
        "avatar": u["avatar"],
        "bio": u.get("bio",""),
        "cover_color": u.get("cover_color","#2d6a4f"),
        "nb_followers": len(u.get("followers",[])),
        "nb_following": len(u.get("following",[])),
        "is_following": is_following
    })

@app.route("/api/abonner/<user_id>", methods=["POST"])
def api_abonner(user_id):
    if "user_id" not in session:
        return jsonify({"error": "Non connecté"}), 401
    me_id = ObjectId(session["user_id"])
    target_id = ObjectId(user_id)
    me = utilisateurs.find_one({"_id": me_id})
    if target_id in me.get("following",[]):
        utilisateurs.update_one({"_id": me_id}, {"$pull": {"following": target_id}})
        utilisateurs.update_one({"_id": target_id}, {"$pull": {"followers": me_id}})
        following = False
    else:
        utilisateurs.update_one({"_id": me_id}, {"$push": {"following": target_id}})
        utilisateurs.update_one({"_id": target_id}, {"$push": {"followers": me_id}})
        following = True
    target = utilisateurs.find_one({"_id": target_id})
    return jsonify({"following": following, "nb_followers": len(target.get("followers",[]))})

# ===== API PUBLICATIONS =====
@app.route("/api/feed")
def api_feed():
    tag = request.args.get("tag")
    user_filter = request.args.get("user_id")
    query = {}
    if tag:
        query["tags"] = tag
    if user_filter:
        query["auteur_id"] = ObjectId(user_filter)
    pubs = list(publications.find(query).sort("date", -1).limit(30))
    user_id = session.get("user_id")
    result = []
    for p in pubs:
        p["_id"] = str(p["_id"])
        p["auteur_id"] = str(p["auteur_id"])
        p["date"] = p["date"].strftime("%d/%m/%Y %H:%M") if p.get("date") else ""
        p["nb_likes"] = len(p.get("likes",[]))
        p["liked_by_me"] = ObjectId(user_id) in p.get("likes",[]) if user_id else False
        p["likes"] = [str(x) for x in p.get("likes",[])]
        for c in p.get("commentaires",[]):
            c["_id"] = str(c.get("_id",""))
            c["auteur_id"] = str(c.get("auteur_id",""))
            c["date"] = c["date"].strftime("%d/%m/%Y %H:%M") if c.get("date") else ""
        result.append(p)
    return jsonify(result)

@app.route("/api/publier", methods=["POST"])
def api_publier():
    if "user_id" not in session:
        return jsonify({"error": "Non connecté"}), 401
    data = request.get_json()
    me = utilisateurs.find_one({"_id": ObjectId(session["user_id"])})
    tags = [t.strip().lower() for t in data.get("tags","").split(",") if t.strip()]
    pub = {
        "auteur_id": me["_id"],
        "auteur_pseudo": me["pseudo"],
        "auteur_avatar": me["avatar"],
        "contenu": data.get("contenu",""),
        "tags": tags,
        "likes": [],
        "commentaires": [],
        "date": datetime.now()
    }
    r = publications.insert_one(pub)
    return jsonify({"ok": True, "id": str(r.inserted_id)})

@app.route("/api/like/<pub_id>", methods=["POST"])
def api_like(pub_id):
    if "user_id" not in session:
        return jsonify({"error": "Non connecté"}), 401
    uid = ObjectId(session["user_id"])
    pub = publications.find_one({"_id": ObjectId(pub_id)})
    if uid in pub.get("likes",[]):
        publications.update_one({"_id": ObjectId(pub_id)}, {"$pull": {"likes": uid}})
        liked = False
    else:
        publications.update_one({"_id": ObjectId(pub_id)}, {"$push": {"likes": uid}})
        liked = True
    nb = publications.find_one({"_id": ObjectId(pub_id)})
    return jsonify({"liked": liked, "nb_likes": len(nb.get("likes",[]))})

@app.route("/api/commenter/<pub_id>", methods=["POST"])
def api_commenter(pub_id):
    if "user_id" not in session:
        return jsonify({"error": "Non connecté"}), 401
    data = request.get_json()
    me = utilisateurs.find_one({"_id": ObjectId(session["user_id"])})
    comment = {
        "_id": ObjectId(),
        "auteur_id": me["_id"],
        "auteur_pseudo": me["pseudo"],
        "auteur_avatar": me["avatar"],
        "texte": data.get("texte",""),
        "date": datetime.now()
    }
    publications.update_one({"_id": ObjectId(pub_id)}, {"$push": {"commentaires": comment}})
    return jsonify({"ok": True, "pseudo": me["pseudo"], "avatar": me["avatar"], "texte": comment["texte"]})

@app.route("/api/top3")
def api_top3():
    pubs = list(publications.find())
    pubs.sort(key=lambda x: len(x.get("likes",[])), reverse=True)
    result = []
    for p in pubs[:3]:
        result.append({
            "_id": str(p["_id"]),
            "auteur_pseudo": p["auteur_pseudo"],
            "auteur_avatar": p["auteur_avatar"],
            "contenu": p["contenu"][:80] + "...",
            "nb_likes": len(p.get("likes",[]))
        })
    return jsonify(result)

# ===== API COMMUNAUTES =====
@app.route("/api/communautes")
def api_communautes():
    comms = list(communautes.find())
    user_id = session.get("user_id")
    result = []
    for c in comms:
        is_member = ObjectId(user_id) in c.get("membres",[]) if user_id else False
        result.append({
            "_id": str(c["_id"]),
            "nom": c["nom"],
            "description": c["description"],
            "emoji": c["emoji"],
            "nb_membres": len(c.get("membres",[])),
            "tags": c.get("tags",[]),
            "is_member": is_member
        })
    return jsonify(result)

@app.route("/api/rejoindre/<comm_id>", methods=["POST"])
def api_rejoindre(comm_id):
    if "user_id" not in session:
        return jsonify({"error": "Non connecté"}), 401
    uid = ObjectId(session["user_id"])
    c = communautes.find_one({"_id": ObjectId(comm_id)})
    if uid in c.get("membres",[]):
        communautes.update_one({"_id": ObjectId(comm_id)}, {"$pull": {"membres": uid}})
        joined = False
    else:
        communautes.update_one({"_id": ObjectId(comm_id)}, {"$push": {"membres": uid}})
        joined = True
    c2 = communautes.find_one({"_id": ObjectId(comm_id)})
    return jsonify({"joined": joined, "nb_membres": len(c2.get("membres",[]))})

@app.route("/api/creer_communaute", methods=["POST"])
def api_creer_communaute():
    if "user_id" not in session:
        return jsonify({"error": "Non connecté"}), 401
    data = request.get_json()
    c = {
        "nom": data.get("nom",""),
        "description": data.get("description",""),
        "emoji": data.get("emoji","🌱"),
        "membres": [ObjectId(session["user_id"])],
        "tags": [t.strip() for t in data.get("tags","").split(",") if t.strip()],
        "createur_id": ObjectId(session["user_id"])
    }
    r = communautes.insert_one(c)
    return jsonify({"ok": True, "id": str(r.inserted_id)})

if __name__ == "__main__":
    app.run(debug=True, port=5000)
