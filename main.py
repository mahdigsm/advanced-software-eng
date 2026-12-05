import requests

BASE_URL = "http://127.0.0.1:8000"


def main():
    # 1. Add a new student to the database
    new_student = {
        "name": "Mahdi Ghasemi",
        "major": "Software Engineering",
        "university": "Islamic Azad University",
    }
    create_response = requests.post(f"{BASE_URL}/students", json=new_student)
    created_student = create_response.json()
    print("Created Student:", created_student)

    # 2. Get all students from the database
    list_response = requests.get(f"{BASE_URL}/students")
    print("All Students:", list_response.json())

    # 3. Get the newly created student by ID
    student_id = created_student["id"]
    detail_response = requests.get(f"{BASE_URL}/students/{student_id}")
    print(f"Student #{student_id}:", detail_response.json())


if __name__ == "__main__":
    main()
