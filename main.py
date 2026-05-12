from fastapi import FastAPI
from pydantic import BaseModel
import pickle
import pandas as pd
import logging
from typing import List, Optional
import uvicorn
from sklearn.preprocessing import OrdinalEncoder
from database import engine, SessionLocal
from models import Base, Prediction


Base.metadata.create_all(bind=engine)

logging.basicConfig(level=logging.INFO)
logging = logging.getLogger(__name__)

# Loading model
try:
    with open("iris.joblib", "rb") as file:
        model = pickle.load(file)
        logging.info("Model loaded successfully!!")

except Exception as e:
    logging.error(f"Error loading model: {e}")

# Loading mapping
try:
    with open("species_mapping.joblib", "rb") as file:
        reverse_mapping = pickle.load(file)
        logging.info("Species mapping loaded successfully!!")

except Exception as e:
    logging.error(f"Error loading species mapping: {e}")


app = FastAPI(title="Iris Species")

def clear_data(frame):
    df = frame.copy()
    cat_columns = ['species']
    num_columns = ['sepal_length', 'sepal_width', 'petal_length', 'petal_width']
    
    # Анализ и очистка данных

    df['species'].replace({'setosa': 0, 'versicolor': 1, 'virginica': 2}, inplace=True)
    
    df = df.reset_index(drop=True)
    
    ordinal = OrdinalEncoder()
    ordinal.fit(df[cat_columns])
    Ordinal_encoded = ordinal.transform(df[cat_columns])
    df_ordinal = pd.DataFrame(Ordinal_encoded, columns=cat_columns)
    df[cat_columns] = df_ordinal[cat_columns]
    return df

class IrisFeatures(BaseModel):
    sepal_length: float
    sepal_width: float
    petal_length: float
    petal_width: float


@app.post("/predict", summary="Predict iris species")
async def predict(iris: IrisFeatures):
    """
    Predict iris species
    """
    try:
        columns_names = ["sepal_length", "sepal_width", "petal_length", "petal_width",]
        input_data = pd.DataFrame([iris.dict()])
        input_data.columns = columns_names
        clean_df = input_data
        print(clean_df)
        predict = model.predict(clean_df)[0]
        species = reverse_mapping[predict]
        logging.info(f"Predicted species: {species}")

        
        db = SessionLocal()

        record = Prediction(
            sepal_length=iris.sepal_length,
            sepal_width=iris.sepal_width,
            petal_length=iris.petal_length,
            petal_width=iris.petal_width,
            prediction=species
        )

        db.add(record)
        db.commit()
        db.close()
        
        return {"predicted_species": species}
        
    
    except Exception as e:
        logging.error(f"Prediction error: {e}")
        return {"error": str(e)}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8005)