import psycopg2
import pandas as pd
from sklearn.datasets import load_iris
from sklearn.linear_model import LogisticRegression
import joblib
from datetime import datetime
import numpy as np
import os


# Loading dataset 
data = load_iris()
df = pd.DataFrame(data.data, columns=["f1", "f2", "f3", "f4"])
df["target"] = data.target

# Train model only if not exists
if not os.path.exists("model.pkl"):
    X = df[["f1", "f2", "f3", "f4"]]
    y = df["target"]

    model = LogisticRegression(max_iter=200)
    model.fit(X, y)

    joblib.dump(model, "model.pkl")

# Connection to database

conn = psycopg2.connect(
    dbname="db_name",
    user="db_user",
    password="db_password",
    host="localhost",
    port="5432"
)
cursor = conn.cursor()


# Creating tables

cursor.execute("""
CREATE TABLE IF NOT EXISTS input_data (
    id SERIAL PRIMARY KEY,
    f1 FLOAT,
    f2 FLOAT,
    f3 FLOAT,
    f4 FLOAT,
    processed BOOLEAN DEFAULT FALSE
);
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS predictions (
    id SERIAL PRIMARY KEY,
    prediction INT,
    prediction_timestamp TIMESTAMP
);
""")

conn.commit()

# Inserting data

cursor.execute("SELECT COUNT(*) FROM input_data;")
count = cursor.fetchone()[0]

if count == 0:
    for _, row in df.iterrows():
        cursor.execute(
            "INSERT INTO input_data (f1, f2, f3, f4, processed) VALUES (%s, %s, %s, %s, FALSE)",
            (float(row.f1), float(row.f2), float(row.f3), float(row.f4))
        )
    conn.commit()
    print("Initial data inserted")

# Loading model

new_data = np.random.rand(5, 4).tolist()

for row in new_data:
    cursor.execute(
        "INSERT INTO input_data (f1, f2, f3, f4, processed) VALUES (%s, %s, %s, %s, FALSE)",
        (row[0], row[1], row[2], row[3])
    )

conn.commit()
print("New data inserted")

# Loading model

model = joblib.load("model.pkl")


# Read only new data

cursor.execute("""
SELECT id, f1, f2, f3, f4
FROM input_data
WHERE processed = FALSE;
""")

rows = cursor.fetchall()


# predict + save + mark

for row in rows:
    id_, f1, f2, f3, f4 = row

    input_df = pd.DataFrame([[f1, f2, f3, f4]], columns=["f1", "f2", "f3", "f4"])
    
    pred = model.predict(input_df)[0]
    
    pred_int = int(pred)  

    cursor.execute( 
        "INSERT INTO predictions (prediction, prediction_timestamp) VALUES (%s, %s)",
        (pred_int, datetime.now())
    )

    cursor.execute(
        "UPDATE input_data SET processed = TRUE WHERE id = %s",
        (id_,)
    )

conn.commit()

print(f"Processed {len(rows)} new rows")

# Closing connection

cursor.close()
conn.close()

print("Pipeline finished")