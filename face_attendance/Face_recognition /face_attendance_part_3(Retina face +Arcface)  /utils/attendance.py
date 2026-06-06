import pandas as pd
from datetime import datetime

def mark_attendance(name):
    file = "attendance.csv"

    now = datetime.now()
    time = now.strftime("%H:%M:%S")

    df = pd.read_csv(file)

    if name not in df["Name"].values:
        new_entry = {"Name": name, "Time": time}
        df = df.append(new_entry, ignore_index=True)
        df.to_csv(file, index=False)