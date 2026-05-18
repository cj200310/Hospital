import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.models import load_model
import os
import pickle

class LSTMEnvironmentPredictor:
    def __init__(self):
        self.model = None
        self.temp_scaler = MinMaxScaler(feature_range=(0, 1))
        self.humi_scaler = MinMaxScaler(feature_range=(0, 1))
        self.model_path = os.path.join(os.path.dirname(__file__), '../models/lstm_env_model.h5')
        self.scaler_path = os.path.join(os.path.dirname(__file__), '../models/scalers.pkl')
        self.time_steps = 24  

    def create_dataset(self, data, time_steps=24):
        X, y = [], []
        for i in range(time_steps, len(data)):
            X.append(data[i-time_steps:i, :])
            y.append(data[i, :])
        return np.array(X), np.array(y)

    def train_model(self, temperature_data, humidity_data, epochs=20, units=50, batch_size=64):
        temp_values = np.array(temperature_data).reshape(-1, 1)
        humi_values = np.array(humidity_data).reshape(-1, 1)
        
        temp_scaled = self.temp_scaler.fit_transform(temp_values)
        humi_scaled = self.humi_scaler.fit_transform(humi_values)
        
        combined_data = np.concatenate([temp_scaled, humi_scaled], axis=1)
        
        X, y = self.create_dataset(combined_data, self.time_steps)
        X = np.reshape(X, (X.shape[0], X.shape[1], 2))
        
        self.model = Sequential()
        self.model.add(LSTM(units=units, return_sequences=True, input_shape=(X.shape[1], 2)))
        self.model.add(Dropout(0.2))
        self.model.add(LSTM(units=units, return_sequences=False))
        self.model.add(Dropout(0.2))
        self.model.add(Dense(units=2))
        
        self.model.compile(optimizer='adam', loss='mean_squared_error')
        self.model.fit(X, y, batch_size=batch_size, epochs=epochs, verbose=0)
        
        os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
        self.model.save(self.model_path)
        
        with open(self.scaler_path, 'wb') as f:
            pickle.dump((self.temp_scaler, self.humi_scaler), f)
        
        return {
            'status': 'success',
            'message': 'Model trained successfully',
            'samples_used': len(temperature_data),
            'epochs': epochs,
            'units': units
        }

    def load_model(self):
        if os.path.exists(self.model_path) and os.path.exists(self.scaler_path):
            self.model = load_model(self.model_path)
            with open(self.scaler_path, 'rb') as f:
                self.temp_scaler, self.humi_scaler = pickle.load(f)
            return True
        return False

    def predict(self, recent_temp_data, recent_humi_data, steps=24):
        if self.model is None and not self.load_model():
            raise Exception("Model not trained or loaded")
        
        temp_scaled = self.temp_scaler.transform(np.array(recent_temp_data).reshape(-1, 1))
        humi_scaled = self.humi_scaler.transform(np.array(recent_humi_data).reshape(-1, 1))
        
        input_data = np.concatenate([temp_scaled, humi_scaled], axis=1)
        input_sequence = input_data[-self.time_steps:]
        input_sequence = np.reshape(input_sequence, (1, self.time_steps, 2))
        
        predictions = []
        current_sequence = input_sequence
        
        for _ in range(steps):
            next_pred = self.model.predict(current_sequence, verbose=0)
            predictions.append(next_pred[0])
            next_pred_reshaped = np.reshape(next_pred, (1, 1, 2))
            current_sequence = np.concatenate([current_sequence[:, 1:, :], next_pred_reshaped], axis=1)
        
        predictions = np.array(predictions)
        
        temp_pred = self.temp_scaler.inverse_transform(predictions[:, 0].reshape(-1, 1)).flatten()
        humi_pred = self.humi_scaler.inverse_transform(predictions[:, 1].reshape(-1, 1)).flatten()
        
        return {
            'temperature': temp_pred.tolist(),
            'humidity': humi_pred.tolist()
        }

    def is_model_trained(self):
        return os.path.exists(self.model_path) and os.path.exists(self.scaler_path)