from sklearn.model_selection import train_test_split, StratifiedKFold
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
import json

import matplotlib.pyplot as plt


from api import api_function
from data import data_functions, user_model_data

import pickle
from pathlib import Path


MIN_RATINGS = 10
MIN_PER_ANSWER = 2      #Fewest Try and fewest Pass ratings needed to train


#A model needs examples of both answers to learn the difference
def can_train(rows):
    accepted = sum(row[-1] for row in rows)
    rejected = len(rows) - accepted
    return len(rows) >= MIN_RATINGS and min(accepted, rejected) >= MIN_PER_ANSWER


#Trains a scaler and model on rows whose cuisine is replaced by its acceptance share
def fit_model(rows, shares, liked=None):
    features, response = api_function.insert_frequency(rows, shares, liked)
    scaler = StandardScaler()
    model = LogisticRegression(max_iter=1000, C=1.0)
    model.fit(scaler.fit_transform(features), response)
    return model, scaler


#Scores rows the model has not seen. Shares must come from the training rows only
def score_model(model, scaler, rows, shares, liked=None):
    features, response = api_function.insert_frequency(rows, shares, liked)
    return model.score(scaler.transform(features), response)


#Cross validation without data leakage: in every round, the cuisine shares, the scaler
#and the model learn only from the training rows, never from the rows being scored
def cross_validate(rows, liked=None):
    response = [row[-1] for row in rows]
    accepted = sum(response)
    folds = min(5, accepted, len(rows) - accepted)      #Every fold needs both answers

    #Shuffled so the score does not depend on the order ratings were stored in
    splitter = StratifiedKFold(n_splits=folds, shuffle=True, random_state=42)

    scores = []
    for train_index, test_index in splitter.split(rows, response):
        train_rows = [rows[i] for i in train_index]
        test_rows = [rows[i] for i in test_index]

        shares = api_function.cuisine_shares(train_rows, liked)
        model, scaler = fit_model(train_rows, shares, liked)
        scores.append(score_model(model, scaler, test_rows, shares, liked))

    return scores


#Returns None, without saving, when the ratings do not have enough variety to learn from.
#"liked" is the cuisines selected on the setup form. Suggestions must use the same ones as training
def train_save_model(connection, user_id, coldstart, prod_mode, liked=None):


    #Gathers all feature data
    feature_data = data_functions.join_interaction_restaurant(connection, user_id)      #Get all interaction/restaurant data

    if not can_train(feature_data):
        print(f"Not enough variety to train: need {MIN_RATINGS} ratings with at least {MIN_PER_ANSWER} of each answer")
        return None


    #(1) Measure accuracy on ratings the model has not seen
    train_rows, test_rows = train_test_split(feature_data, test_size=0.2, random_state=42,
                                             stratify=[row[-1] for row in feature_data])
    train_shares = api_function.cuisine_shares(train_rows, liked)
    test_model, test_scaler = fit_model(train_rows, train_shares, liked)

    train_score = score_model(test_model, test_scaler, train_rows, train_shares, liked)
    test_score = score_model(test_model, test_scaler, test_rows, train_shares, liked)
    print(f"Train: {train_score:.1%}, Test: {test_score:.1%}, Diff: {abs(train_score-test_score):.1%} \n")

    cv_scores = cross_validate(feature_data, liked)
    cv_mean = sum(cv_scores) / len(cv_scores)
    print(f"CV score results: {[f'{cv:.1%}' for cv in cv_scores]} \n")


    #(2) Train the model that gets saved on every rating, with the same shares used when suggesting
    frequency = api_function.find_frequency(connection, user_id, liked)
    logistic_model, logistic_scaler = fit_model(feature_data, frequency, liked)

    if not (coldstart or prod_mode):
        #LOGISTIC REGRESSION FEATURE IMPORTANCE
        print(f"\n{'='*60}")
        print("FEATURE IMPORTANCE")
        print(f"{'='*60}")

        feature_names = ["Dine in Options", "Takeout options", "Vegan options", "Price level", "Cuisine", "Rating", "Rating Count", "Open status", "Drive time"]

        #Same order as feature data (feature data is in order of join function)
        coef = logistic_model.coef_[0]
        importance = abs(coef)

        sorted_pairs = sorted(zip(feature_names, importance), key=lambda x: x[1], reverse=True)

        for name, imp in sorted_pairs:
            bar = '█' * int(imp * 100)
            print(f"{name:15} {imp:.3f} {bar} \n")
            
            
        test_features, y_test = api_function.insert_frequency(test_rows, train_shares, liked)
        prediction = test_model.predict(test_scaler.transform(test_features))
        # VISUALIZATION
        print(f"\n{'='*60}")
        print("CREATING VISUALIZATIONS")
        print(f"{'='*60}")

        # Scatter plot
        plt.figure(figsize=(10, 6))
        plt.scatter(range(len(y_test)), y_test, label='Actual', alpha=0.6, color='blue')
        plt.scatter(range(len(prediction)), prediction, label='Predicted', alpha=0.6, color='red')
        plt.axhline(y=0.5, color='green', linestyle='--', label='Decision Boundary (0.5)')
        plt.xlabel('Test Sample Index')
        plt.ylabel('Value')
        plt.title('Predictions vs Actual Values')
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.show()

    if coldstart or prod_mode:
        save_model = True
    else:
        answer = input("Do you want to save model? (yes/no): ").lower()
        save_model = (answer == "yes")

    if save_model:
        #Saving model and scaler 

        user_model_data.save_user_model(connection, user_id, logistic_model, logistic_scaler, float(cv_mean), len(feature_data))
        connection.commit()

        metadata = {
            "user_id": user_id,
            "cv_mean": float(cv_mean),
            "train_score": train_score,
            "test_score": test_score, 
            "interaction_count": len(feature_data)
        }

        return metadata
    
    else:
        return "Not saved"
