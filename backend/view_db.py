"""Quick script to view database contents."""
import sqlite3
import json

db_path = "instance/skillforge.db"
conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row

def show_tables():
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
    print("\n📋 TABLES IN DATABASE:")
    print("-" * 40)
    for row in cursor:
        print(f"  • {row['name']}")

def show_question_sets():
    cursor = conn.execute("""
        SELECT id, user_email, level, generation_method, generated_at 
        FROM generated_question_sets 
        ORDER BY generated_at DESC
    """)
    print("\n📝 QUESTION SETS:")
    print("-" * 80)
    for row in cursor:
        print(f"  ID: {row['id']} | {row['user_email']} | {row['level']} | {row['generation_method']} | {row['generated_at']}")

def show_questions(set_id=None):
    query = """
        SELECT q.question_set_id, q.question_index, q.function_name, 
               substr(q.question_text, 1, 50) as preview, q.verified,
               (SELECT COUNT(*) FROM test_cases tc WHERE tc.question_id = q.id) as test_count
        FROM questions q
    """
    if set_id:
        query += f" WHERE q.question_set_id = {set_id}"
    query += " ORDER BY q.question_set_id DESC, q.question_index"
    
    cursor = conn.execute(query)
    print(f"\n❓ QUESTIONS{f' (Set {set_id})' if set_id else ''}:")
    print("-" * 100)
    print(f"  {'Set':>3} | {'#':>1} | {'Function Name':<25} | {'Preview':<40} | {'Tests':>5} | {'✓':>1}")
    print("-" * 100)
    for row in cursor:
        print(f"  {row['question_set_id']:>3} | {row['question_index']:>1} | {row['function_name']:<25} | {row['preview']:<40} | {row['test_count']:>5} | {'✅' if row['verified'] else '❌'}")

def show_test_cases(question_id):
    cursor = conn.execute("""
        SELECT tc.*, q.function_name
        FROM test_cases tc
        JOIN questions q ON tc.question_id = q.id
        WHERE tc.question_id = ?
    """, (question_id,))
    print(f"\n🧪 TEST CASES FOR QUESTION {question_id}:")
    print("-" * 60)
    for row in cursor:
        visibility = "👁️ Visible" if row['visible'] else "🔒 Hidden"
        print(f"  {visibility}: {row['input_value']} → {row['expected_output']}")

def show_users():
    cursor = conn.execute("SELECT id, email, name FROM users")
    print("\n👤 USERS:")
    print("-" * 60)
    for row in cursor:
        print(f"  {row['id']}: {row['email']} ({row['name']})")

def show_assessments():
    cursor = conn.execute("""
        SELECT a.id, u.email, a.level, a.status, a.score_percent, a.passed_questions, a.total_questions
        FROM assessments a
        JOIN users u ON a.user_id = u.id
        ORDER BY a.started_at DESC
        LIMIT 10
    """)
    print("\n📊 RECENT ASSESSMENTS:")
    print("-" * 80)
    for row in cursor:
        print(f"  {row['id']}: {row['email']} | {row['level']} | {row['status']} | Score: {row['score_percent']}% | {row['passed_questions']}/{row['total_questions']}")

if __name__ == "__main__":
    show_tables()
    show_users()
    show_question_sets()
    show_questions()
    show_assessments()
    
    # Uncomment to see specific details:
    # show_questions(set_id=2)  # Questions for a specific set
    # show_test_cases(question_id=6)  # Test cases for a specific question
    
    conn.close()
    print("\n✅ Done!")

