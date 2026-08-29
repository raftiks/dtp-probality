from typing import Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn
import joblib
import pandas as pd
from databases import Database
from contextlib import asynccontextmanager
import os

class ClientData(BaseModel):
    intersection: Optional[float]
    weather_1: Optional[str]
    party_count: Optional[int]
    primary_collision_factor: Optional[str]
    road_surface: Optional[str]
    lighting: Optional[str]
    distance: Optional[float]
    party_sobriety: Optional[str]
    collision_day_of_week: Optional[int]
    collision_month: Optional[int]

class ReturnClient(ClientData):
    id: Optional[int]
    target: Optional[int]
    probability: Optional[float]
    risk_level: Optional[str]

DATABASE_URL = "postgresql://postgres:12345@localhost/postgres"
database = Database(url=DATABASE_URL)

# Управление подключением через lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):
    await database.connect()
    yield 
    await database.disconnect()

app = FastAPI(lifespan=lifespan)


MODEL_PATH = os.path.join(os.path.dirname(__file__), "..", "model", "catboost_model.pkl")
model = joblib.load(MODEL_PATH)

def get_prediction(client: ClientData):

    data = pd.DataFrame([client.model_dump()])

    # Предсказание вероятности
    prediction = model.predict(data)
    prob = model.predict_proba(data)[0][1]  # вероятность ДТП
    risk_level = "Высокий риск" if prob > 0.6 else "Низкий риск"

    return {
        "prediction": int(prediction[0]),
        "probability": round(float(prob), 3),
        "risk_level": risk_level
    }



@app.post("/score")
def score(client: ClientData):
    result = get_prediction(client)
    return result


@app.post("/client")
async def create_client(client: ClientData):

    pred_result = get_prediction(client)

    prediction = pred_result["prediction"]
    probability = pred_result["probability"]
    risk_level = pred_result["risk_level"]


    query = """
    INSERT INTO public.client_predict(intersection, weather_1, party_count, primary_collision_factor, road_surface, 
    lighting, distance, party_sobriety, collision_day_of_week, collision_month, target) 
    VALUES (:intersection, :weather_1, :party_count, :primary_collision_factor,:road_surface, :lighting, :distance, 
    :party_sobriety, :collision_day_of_week, :collision_month, :target)
    RETURNING id;
    """
    values = {"intersection": client.intersection, "weather_1": client.weather_1,
              "party_count": client.party_count, "primary_collision_factor": client.primary_collision_factor,
              "road_surface": client.road_surface, "lighting": client.lighting, "distance": client.distance,
              "party_sobriety": client.party_sobriety, "collision_day_of_week": client.collision_day_of_week,
              "collision_month": client.collision_month, "target": prediction}

    try:
        user_id = await database.execute(query = query, values = values)
        return {**client.model_dump(), "id": user_id, "target": prediction, "probability": probability, "risk_level": risk_level}
    except Exception as e:
        print("Ошибка при вставке", e)
        raise HTTPException(status_code=500, detail="Failed to create user")


@app.get("/")
def root():
    return {"message": "Server is running"}


if __name__ == "__main__":
    uvicorn.run("fastapi_model:app", reload=True)