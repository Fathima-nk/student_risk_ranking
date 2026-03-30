from collections import OrderedDict
from flask import Flask, jsonify
from services.marks_trend import (
    calculate_exam_score,
    calculate_attendance_score,
    calculate_homework_score,
    calculate_achievement_score
)

app = Flask(__name__)
app.json.sort_keys = False


def student_risk_ranking(student_id):

    exam = calculate_exam_score(student_id)
    attendance = calculate_attendance_score(student_id)
    homework = calculate_homework_score(student_id)
    achievement = calculate_achievement_score(student_id)

    # extract current scores
    exam_score       = 0.0
    attendance_score = 0.0
    homework_score   = 0.0
    achievement_score = 0.0

    try:
        exam_score       = float(exam.get("exam_score", 0))
        attendance_score = float(attendance.get("attendance_score", 0))
        homework_score   = float(homework.get("homework_score", 0))
        achievement_score = float(achievement.get("achievement_score", 0))
    except (ValueError, TypeError) as e:
        print(f"Warning: Could not convert some scores for student {student_id}: {e}")

    # Calculate weighted score
    # weighted total score
    total_score = (
        exam_score * 0.4 +
        attendance_score * 0.3 +
        homework_score * 0.2 +
        achievement_score * 0.1
    )

    # risk level
    if total_score < 40:
        risk = "High"
    elif total_score < 70:
        risk = "Medium"
    else:
        risk = "Low"

    return {
        "student_id": student_id,
        "exam": exam,
        "attendance": attendance,
        "homework": homework,
        "achievement": achievement,
        "risk_score":total_score,
        "risk_level": risk
    }

@app.route("/student-risk/<int:student_id>", methods=["GET"])
def get_student_risk(student_id):
    result = student_risk_ranking(student_id)
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True)