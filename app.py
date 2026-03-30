'''from flask import Flask, jsonify
from services.risk_score import student_risk_ranking

app = Flask(__name__)


@app.route("/")
def home():
    return "Student Risk API Running"


@app.route("/student-risk/<int:student_id>", methods=["GET"])
def get_student_risk(student_id):
    result = student_risk(student_id)
    return jsonify(result, sort_keys=False)


if __name__ == "__main__":
    app.run(debug=True)'''
