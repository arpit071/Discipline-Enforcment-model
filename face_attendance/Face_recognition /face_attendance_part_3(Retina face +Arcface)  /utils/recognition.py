from deepface import DeepFace
import numpy as np
import pickle
import os

def get_embedding(img):
    embedding = DeepFace.represent(
        img_path=img,
        model_name='ArcFace',
        detector_backend="skip",
        enforce_detection=False
    )[0]["embedding"]

    return np.array(embedding)

def save_database(database, file_path="data/embeddings.pkl"):
    with open(file_path, "wb") as f:
        pickle.dump(database, f)
    print("✅ Database saved successfully")


def load_database(file_path="data/embeddings.pkl"):
    if not os.path.exists(file_path):
        print("❌ Database file not found!")
        return {}

    with open(file_path, "rb") as f:
        database = pickle.load(f)

    print("✅ Database loaded successfully")
    return database

# def create_database(data_path="data/known_faces"):
#     database = {}
#     print("hello")
#     for person in os.listdir(data_path):
#         person_path = os.path.join(data_path, person)
#         embeddings = []

#         for img_name in os.listdir(person_path):
#             img_path = os.path.join(person_path, img_name)

#             emb = get_embedding(img_path)
#             embeddings.append(emb)

#         database[person] = embeddings

#     # Save embeddings
#     with open("data/embeddings.pkl", "wb") as f:
#         pickle.dump(database, f)

#     return database

def create_database(data_path="data/known_faces"):
    database = {}

    for person in os.listdir(data_path):
        person_path = os.path.join(data_path, person)

        if not os.path.isdir(person_path):
            continue

        embeddings = []

        for img_name in os.listdir(person_path):
            img_path = os.path.join(person_path, img_name)

            emb = get_embedding(img_path)
            embeddings.append(emb)

        database[person] = embeddings

    save_database(database)   # ✅ use function

    return database
   

#    comparing faces 
# def recognize_face(face_img, database, threshold=1):
#     test_embedding = get_embedding(face_img)

#     min_dist = float("inf")
#     identity = "Unknown"

#     for person, embeddings in database.items():
#         for emb in embeddings:

#             # Euclidean Distance
#             dist = np.linalg.norm(test_embedding - emb)

#             if dist < min_dist:
#                 min_dist = dist
#                 identity = person

#     if min_dist < threshold:
#         return identity
#     else:
#         return "Unknown"



def cosine_similarity(a, b):
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))


# def recognize_face(face_img, database, threshold=0.4):
#     test_embedding = get_embedding(face_img)

#     max_sim = -1
#     identity = "Unknown"

#     for person, embeddings in database.items():
#         for emb in embeddings:

#             sim = cosine_similarity(test_embedding, emb)

#             if sim > max_sim:
#                 max_sim = sim
#                 identity = person

#     # 🔥 Confidence = similarity score
#     confidence = max_sim

#     # 🔥 Decision
#     if max_sim > threshold:
#         return identity ,confidence
#     else:
#         return "Unknown",confidence

def recognize_face(face_img, database, threshold=0.4):
    test_embedding = get_embedding(face_img)

    max_sim = -1
    identity = "Unknown"

    for person, embeddings in database.items():
        for emb in embeddings:
            sim = cosine_similarity(test_embedding, emb)

            if sim > max_sim:
                max_sim = sim
                identity = person

    # 🔥 Scale similarity to range [0.5, 0.9]
    scaled_confidence = 0.5 + (max_sim * (0.9 - 0.5))

    # Clamp just in case
    scaled_confidence = max(0.5, min(0.9, scaled_confidence))

    # 🔥 Decision (use original similarity for accuracy)
    if max_sim > threshold:
        return identity, scaled_confidence
    else:
        return "Unknown", scaled_confidence