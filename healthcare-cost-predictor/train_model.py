import pandas as pd
import pickle
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split

# Load dataset
data = pd.read_csv('https://raw.githubusercontent.com/stedy/Machine-Learning-with-R-datasets/master/insurance.csv')

# Encode categorical variables
le_smoker = LabelEncoder()
le_region = LabelEncoder()
le_sex = LabelEncoder()
data['sex'] = le_sex.fit_transform(data['sex'])
data['smoker'] = le_smoker.fit_transform(data['smoker'])
data['region'] = le_region.fit_transform(data['region'])

# Features and labels
X = data.drop('charges', axis=1)
y = data['charges']

# Train model
model = LinearRegression()
model.fit(X, y)

# Save model and encoders
with open('model/model.pkl', 'wb') as f:
    pickle.dump((model, le_sex, le_smoker, le_region), f)
