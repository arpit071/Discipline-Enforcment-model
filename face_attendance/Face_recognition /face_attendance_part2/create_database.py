import cv2
import pickle

from utils.recognition import load_database, create_database




database = create_database()
# database = load_database()
print(database)
print(database.keys())

rahul_embeddings = database["Bhargav"]
print(len(rahul_embeddings))  # number of images

emb = database["Kirti"][0]
print("embeddings size:" , emb.shape)   # (128,)