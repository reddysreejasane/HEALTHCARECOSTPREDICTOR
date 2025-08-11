from flask import Flask, render_template, request, redirect, jsonify,url_for
from werkzeug.utils import secure_filename
import numpy as np
import pickle
from datetime import datetime
import csv
import os
import json
from flask_mail import Mail, Message
import logging
from flask_cors import CORS
from flask import Response
from datetime import datetime

timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
CORS(app)
UPLOAD_FOLDER = 'static/uploads'
PROFILE_FILE = 'user_profile.json'

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
def load_profile():
    if os.path.exists(PROFILE_FILE):
        with open(PROFILE_FILE, 'r') as f:
            return json.load(f)
    return {}

# Save profile data to JSON
def save_profile(data):
    with open(PROFILE_FILE, 'w') as f:
        json.dump(data, f)

@app.route('/profile')
def profile():
    user = load_profile()
    return render_template('profile.html', user=user, edit_mode=False)

@app.route('/edit_profile')
def edit_profile():
    user = load_profile()
    return render_template('profile.html', user=user, edit_mode=True)

@app.route('/update_profile', methods=['POST'])
def update_profile():
    name = request.form.get('name')
    email = request.form.get('email')
    age = request.form.get('age')
    gender = request.form.get('gender')

    user_data = load_profile()
    user_data.update({
        'name': name,
        'email': email,
        'age': age,
        'gender': gender,
    })

    # Handle image upload
    profile_pic = request.files.get('profile_pic')
    if profile_pic and profile_pic.filename != '':
        filename = secure_filename(profile_pic.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        profile_pic.save(filepath)
        user_data['profile_pic'] = f"uploads/{filename}"

    save_profile(user_data)
    return redirect(url_for('profile'))
# Email Configuration
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'healthcarecostpredictor@gmail.com'
app.config['MAIL_PASSWORD'] = 'cdaakxdfdxkbwtjw'
app.config['MAIL_DEFAULT_SENDER'] = 'healthcarecostpredictor@gmail.com'
app.config['MAIL_SUPPRESS_SEND'] = False
app.config['MAIL_DEBUG'] = True

mail = Mail(app)

USER_FILE = 'users.json'

def load_users():
    if os.path.exists(USER_FILE) and os.path.getsize(USER_FILE) > 0:
        with open(USER_FILE, 'r') as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return {}
    return {}

def save_users(users):
    with open(USER_FILE, 'w') as f:
        json.dump(users, f)

# Load model and encoders
model, le_sex, le_smoker, le_region = pickle.load(open('model/model.pkl', 'rb'))

CSV_FILE = 'predictions.csv'

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/about')
def about():
    return render_template('about.html')
@app.route('/form', methods=['GET', 'POST'])
def form():
    if request.method == 'GET':
        return render_template('main.html')

    if request.content_type != 'application/json':
        return jsonify({"error": "Unsupported Media Type. Use application/json."}), 415

    data = request.get_json()

    age = data['age']
    gender = data['gender']
    bmi = data['bmi']
    bmi_category = data['bmi_category']
    smoker = data['smoker']
    name = data['name']
    region = data['region']
    disease = data.get('disease', 'none').strip().lower()
    height = data['height']
    weight = data['weight']

    # 🔍 Basic demographic-based cost
    base_cost = 2000 + age * 20 + bmi * 30
    if gender == 'male':
        base_cost += 200
    if smoker == 'yes':
        base_cost += 3000
    if region=='northeast':
        base_cost+=1000
    if region=='southeast':
        base_cost+=2500
    if region=='northwest':
        base_cost+=5000
    if region=='southwest':
        base_cost+=3000
    

    # 💊 Mock disease cost dictionary (in USD)
    disease_costs_usd = {
        "diabetes": 3000,
        "hypertension": 2500,
        "cancer": 15000,
        "asthma": 2000,
        "heart disease": 12000,
        "heart attack": 12000,
        "heartattack": 12000,
        "covid-19": 3500,
        "stroke": 10000,
        "arthritis": 2200,
        "depression": 1800,
        "none": 0
    }

    # Fallback cost if disease isn't listed
    disease_cost_usd = disease_costs_usd.get(disease, 5000 if disease != "none" else 0)

    total_usd = base_cost + disease_cost_usd
    total_inr = total_usd * 83  # USD to INR conversion

    prediction = {
        "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        "name": name,
        "age": age,
        "gender": gender,
        "bmi": bmi,
        "bmi_category": bmi_category,
        "smoker": smoker,
        "region": region,
        "disease": disease,
        "predicted_cost_inr": round(total_inr, 2)
    }

    try:
        with open('prediction_history.json', 'r') as f:
            history = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        history = []

    history.append(prediction)

    with open('prediction_history.json', 'w') as f:
        json.dump(history, f, indent=2)

    return jsonify({"cost": round(total_inr, 2)})

    
@app.route('/history')
def history():
    history_file = "prediction_history.json"
    if os.path.exists(history_file):
        with open(history_file, 'r') as f:
            content = f.read().strip()
            predictions = json.loads(content) if content else []
    else:
        predictions = []

    return render_template('history.html', predictions=predictions)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        password = request.form['password'].strip()

        try:
            with open('users.json', 'r') as f:
                users = json.load(f)

            users = {k.strip().lower(): v.strip() for k, v in users.items()}

            if email in users and users[email] == password:
                return redirect('/form')
            else:
                return render_template('login.html', error="Invalid email or password.")
        except Exception as e:
            return f"Error reading user data: {str(e)}", 500

    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        try:
            with open('users.json', 'r') as f:
                users = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            users = {}

        if email in users:
            return "Email already registered", 409

        users[email] = password

        with open('users.json', 'w') as f:
            json.dump(users, f)

        return redirect('/login')

    return render_template('signup.html')

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form['email'].strip()

        reset_link = f"http://localhost:5000/reset-password/{email}"

        subject = "Password Reset Link"
        body = (
            f"Hi ,\n\n"
            "We received a request to reset your password for your Healthcare Cost Predictor account.\n\n"
            "If you did not make this request, you can safely ignore this email.\n\n"
            "Otherwise, click the link below to set a new password:\n\n"
            f"{reset_link}\n\n"
            
            "Thank you,\n"
            "The Healthcare Cost Predictor Team"
        )


        try:
            send_email(
                sender_email='healthcarecostpredictor@gmail.com',
                sender_name='Healthcare App',
                recipient_email=email,
                subject=subject,
                message_body=body
            )
            message = "A reset link has been sent to your email."
        except Exception as e:
            message = f"Failed to send email: {str(e)}"

        return render_template('forgot_password.html', message=message)

    return render_template('forgot_password.html')

@app.route('/reset-password/<email>', methods=['GET', 'POST'])
def reset_password(email):
    email = email.strip().lower()

    if request.method == 'POST':
        new_password = request.form['new_password'].strip()
        confirm_password = request.form['confirm_password'].strip()

        if new_password != confirm_password:
            return "Passwords do not match. Please try again."

        try:
            if os.path.exists('users.json') and os.path.getsize('users.json') > 0:
                with open('users.json', 'r') as f:
                    users = json.load(f)
            else:
                users = {}

            users = {k.strip().lower(): v for k, v in users.items()}
            users[email] = new_password

            with open('users.json', 'w') as f:
                json.dump(users, f)

            return redirect('/login')

        except Exception as e:
            return f"Error resetting password: {str(e)}"

    return render_template('reset_password.html', email=email)

def send_email(sender_email, sender_name, recipient_email, subject, message_body):
    try:
        msg = Message(subject,
                      sender=(sender_name, sender_email),
                      recipients=[recipient_email])
        msg.body = message_body
        mail.send(msg)
    except Exception as e:
        print(f"❌ Email sending failed: {str(e)}")

@app.route('/test-flask-mail')
def test_flask_mail():
    try:
        msg = Message(
            subject="Flask-Mail Test",
            recipients=["sreejasane24@gmail.com"],
            body="This is a test email from Flask-Mail.",
            sender=("Healthcare App", "healthcarecostpredictor@gmail.com")
        )
        mail.send(msg)
        return "✅ Test email sent successfully!"
    except Exception as e:
        return f"❌ Error: {str(e)}"
@app.route('/save_prediction', methods=['POST'])
def save_prediction():
    try:
        data = request.get_json(force=True)  # <-- force=True helps in debugging

        if not data:
            return jsonify({"error": "No JSON received"}), 400

        prediction = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "name": data.get("name"),
            "age": data.get("age"),
            "gender": data.get("gender"),
            "height": data.get("height"),
            "weight": data.get("weight"),
            "bmi": data.get("bmi"),
            "bmi_category": data.get("bmi_category"),
            "smoker": data.get("smoker"),
            "predicted_cost": data.get("predicted_cost")
        }

        # Create file if it doesn't exist
        if not os.path.exists('prediction_history.json'):
            with open('prediction_history.json', 'w') as f:
                json.dump([], f)

        # Load and append
        with open('prediction_history.json', 'r') as f:
            history = json.load(f)

        history.append(prediction)

        # Save back to file
        with open('prediction_history.json', 'w') as f:
            json.dump(history, f, indent=4)

        return jsonify({"message": "Prediction saved successfully"}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


from flask import Response

from flask import Response

@app.route('/download_history')
def download_history_csv():
    try:
        with open('prediction_history.json', 'r') as f:
            history = json.load(f)

        if not isinstance(history, list) or not history:
            return "No history available.", 404

        # Define fixed column order including 'name'
        fieldnames = [
            "timestamp", "name", "age", "gender", 
            "bmi", "bmi_category", "smoker", "region", "disease", "predicted_cost_inr"
        ]

        output = []
        output.append(','.join(fieldnames))  # Header

        for row in history:
            csv_row = [str(row.get(field, "")) for field in fieldnames]
            output.append(','.join(csv_row))

        csv_content = '\n'.join(output)

        return Response(
            csv_content,
            mimetype="text/csv",
            headers={"Content-Disposition": "attachment;filename=prediction_history.csv"}
        )

    except FileNotFoundError:
        return "No history file exists yet.", 404
    except Exception as e:
        return f"Error generating CSV: {str(e)}", 500


@app.route("/delete_history", methods=["POST"])
def delete_history():
    try:
        json_deleted = False
        csv_deleted = False

        if os.path.exists("prediction_history.json"):
            os.remove("prediction_history.json")
            json_deleted = True
        if os.path.exists("predictions.csv"):
            os.remove("predictions.csv")
            csv_deleted = True

        if not json_deleted and not csv_deleted:
            return jsonify({"message": "No history files found."}), 404

        return jsonify({"message": "History deleted successfully."}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
@app.route('/compare_costs')
def compare_costs():
    try:
        with open('prediction_history.json', 'r') as f:
            history = json.load(f)
    except FileNotFoundError:
        history = []

    # Extract only date and cost
    data = []
    for item in history:
        if 'timestamp' in item and 'predicted_cost_inr' in item:
            data.append({
                'date': item['timestamp'],
                'cost': item['predicted_cost_inr']
            })

    return render_template('compare_costs.html', data=data)
PREDICTIONS_FILE = 'predictions.json'

@app.route('/delete_prediction', methods=['POST'])
def delete_prediction():
    data = request.get_json()
    timestamp_to_delete = data.get('timestamp')

    # Load existing predictions
    try:
        with open('predictions.json', 'r') as file:
            predictions = json.load(file)
    except FileNotFoundError:
        predictions = []

    # Find and remove prediction with matching timestamp
    new_predictions = [p for p in predictions if p.get('timestamp') != timestamp_to_delete]

    if len(new_predictions) == len(predictions):
        return jsonify({"status": "error", "message": "Prediction not found"}), 404

    # Save updated predictions
    with open('predictions.json', 'w') as file:
        json.dump(new_predictions, file, indent=4)

    return jsonify({"status": "success", "message": "Prediction deleted successfully"})

@app.route("/save_prediction_action", methods=["POST"])
def save_prediction_action():
    data = request.get_json()
    if not data or "index" not in data:
        return jsonify({"status": "error", "message": "No index provided"}), 400

    index = data["index"]
    predictions = load_predictions()

    if 0 <= index < len(predictions):
        saved = []
        if os.path.exists(SAVED_FILE):
            with open(SAVED_FILE, "r") as f:
                try:
                    saved = json.load(f)
                except json.JSONDecodeError:
                    saved = []
        saved.append(predictions[index])
        with open(SAVED_FILE, "w") as f:
            json.dump(saved, f, indent=4)

        return jsonify({"status": "success", "message": "Prediction saved successfully"})
    return jsonify({"status": "error", "message": "Invalid index"}), 400


PREDICTIONS_FILE = "predictions.json"
SAVED_FILE = "saved_predictions.json"


def load_predictions():
    if os.path.exists(PREDICTIONS_FILE):
        with open(PREDICTIONS_FILE, "r") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return []
    return []

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
