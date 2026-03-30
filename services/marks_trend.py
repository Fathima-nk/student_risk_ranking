from flask import Flask, jsonify
from db import get_db_connection
from collections import defaultdict, OrderedDict

app = Flask(__name__)

def calculate_exam_score(student_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT m.marks_obtained, im.max_marks
            FROM marks m
            JOIN internal_marks im ON m.internal_id = im.id
            WHERE m.student_id = %s
            ORDER BY im.date ASC
        """
        cursor.execute(query, (student_id,))
        records = cursor.fetchall()

        if not records:
            return {"exam_score": 0.0, "exam_risk": "No Data", "reason": "No exam records found"}

        valid_percentages = []
        for r in records:
            obtained = r["marks_obtained"]
            max_m = r["max_marks"]
            if obtained is None or max_m is None or max_m <= 0:
                continue
            percent = (obtained / max_m) * 100
            valid_percentages.append(percent)

        if not valid_percentages:
            return {"exam_score": 0.0, "exam_risk": "No Data", "reason": "No valid exam scores"}

        avg = sum(valid_percentages) / len(valid_percentages)
        score = round(avg, 2)

        if score >= 75:
            risk = "Low"
            reason = None
        elif score >= 50:
            risk = "Medium"
            reason = None
        else:
            risk = "High"
            reason = f"Overall low exam performance ({score}% average)."

        return {"exam_score": score, "exam_risk": risk, "reason": reason}

    except Exception as e:
        print(f"Exam error for {student_id}: {e}")
        return {"exam_score": 0.0, "exam_risk": "Error", "reason": "Calculation failed"}

    finally:
        if cursor: cursor.close()
        if conn: conn.close()


def calculate_attendance_score(student_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT am.status
            FROM attendance_marked am
            JOIN attendance a ON am.attendance_id = a.id
            WHERE am.student_id = %s
            ORDER BY a.date ASC
        """
        cursor.execute(query, (student_id,))
        records = cursor.fetchall()

        if not records:
            return {"attendance_score": 0.0, "attendance_risk": "No Data", "reason": "No attendance records"}

        scores = []
        late_count = 0
        absent_count = 0
        consecutive_absent = 0
        max_consecutive = 0

        for r in records:
            status = (r["status"] or "").lower().strip()
            if status == "present":
                scores.append(1.0)
                consecutive_absent = 0
            elif status == "late":
                scores.append(0.5)
                late_count += 1
                consecutive_absent = 0
            else:
                scores.append(0.0)
                absent_count += 1
                consecutive_absent += 1
                max_consecutive = max(max_consecutive, consecutive_absent)

        if not scores:
            return {"attendance_score": 0.0, "attendance_risk": "No Data", "reason": "No valid records"}

        avg = sum(scores) / len(scores)
        percent = round(avg * 100, 2)

        if percent >= 90:
            risk = "Low"
            reason = None
        elif percent >= 75:
            risk = "Medium"
            reason = None
        else:
            risk = "High"
            parts = []
            if absent_count >= 8: parts.append(f"{absent_count} absences")
            if late_count >= 6:   parts.append(f"{late_count} lates")
            if max_consecutive >= 4: parts.append(f"{max_consecutive} consecutive absences")
            reason = "High risk due to: " + ", ".join(parts) + "." if parts else f"Low attendance ({percent}%)."

        return {"attendance_score": percent, "attendance_risk": risk, "reason": reason}

    except Exception as e:
        print(f"Attendance error for {student_id}: {e}")
        return {"attendance_score": 0.0, "attendance_risk": "Error", "reason": "Calculation failed"}

    finally:
        if cursor: cursor.close()
        if conn: conn.close()


def calculate_homework_score(student_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT ha.points, ha.remarks, s.subject_name
            FROM homework_assignments ha
            INNER JOIN homeworks h ON ha.homework_id = h.id
            INNER JOIN subjects s ON h.subject_id = s.id
            WHERE ha.student_id = %s
            ORDER BY ha.id ASC
        """
        cursor.execute(query, (student_id,))
        records = cursor.fetchall()

        if not records:
            return {"homework_score": 0.0, "homework_risk": "No Data", "reason": "No homework records"}

        scores = []
        late_count = 0
        max_points = 0
        subject_scores = defaultdict(list)

        for r in records:
            points = r["points"] if r["points"] is not None else 0
            remarks = (r["remarks"] or "").lower().strip()
            subj = r.get("subject_name", "Unknown")

            max_points = max(max_points, points)

            if points > 0:
                norm = min(1.0, points / max(10, max_points))
            elif "late" in remarks:
                norm = 0.5
                late_count += 1
            else:
                norm = 0.0

            scores.append(norm)
            subject_scores[subj].append(norm)

        if not scores:
            return {"homework_score": 0.0, "homework_risk": "No Data", "reason": "No valid homework"}

        avg = sum(scores) / len(scores)
        percent = round(avg * 100, 2)

        if percent >= 80:
            risk = "Low"
            reason = None
        elif percent >= 50:
            risk = "Medium"
            reason = None
        else:
            risk = "High"
            low_subj = []
            for s, slist in subject_scores.items():
                if slist:
                    savg = sum(slist) / len(slist) * 100
                    if savg < 60:
                        low_subj.append(f"{s} ({round(savg,1)}%)")
            subj_text = ", ".join(low_subj) if low_subj else f"overall ({percent}%)"
            late_text = f" + {late_count} late" if late_count > 0 else ""
            reason = f"Low homework completion in {subj_text}{late_text}."

        return {"homework_score": percent, "homework_risk": risk, "reason": reason}

    except Exception as e:
        print(f"Homework error for {student_id}: {e}")
        return {"homework_score": 0.0, "homework_risk": "Error", "reason": "Calculation failed"}

    finally:
        if cursor: cursor.close()
        if conn: conn.close()


def calculate_achievement_score(student_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT sa.status
            FROM student_achievement sa
            JOIN achievements a ON sa.achievement_id = a.id
            WHERE sa.student_id = %s
        """
        cursor.execute(query, (student_id,))
        records = cursor.fetchall()

        if not records:
            return {"achievement_score": 0.0, "achievement_risk": "No Data", "reason": "No achievements"}

        total = 0
        for r in records:
            st = (r["status"] or "").lower()
            if   st == "first":   total += 100
            elif st == "second":  total += 70
            elif st == "third":   total += 50
            else:                 total += 20   

        avg = total / len(records)
        score = round(avg, 2)

        if score >= 70:
            risk = "Low"
            reason = None
        elif score >= 40:
            risk = "Medium"
            reason = None
        else:
            risk = "High"
            reason = "Low participation or no top achievements."

        return {"achievement_score": score, "achievement_risk": risk, "reason": reason}

    except Exception as e:
        print(f"Achievement error for {student_id}: {e}")
        return {"achievement_score": 0.0, "achievement_risk": "Error", "reason": "Calculation failed"}

    finally:
        if cursor: cursor.close()
        if conn: conn.close()