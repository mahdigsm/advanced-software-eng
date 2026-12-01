import requests

BASE_URL = "http://127.0.0.1:8000"


def main():
    # Request student name
    response_name = requests.get(f"{BASE_URL}/name")
    print("Name:", response_name.json()["name"])

    # Request student major
    response_major = requests.get(f"{BASE_URL}/major")
    print("Major:", response_major.json()["major"])

    # Request student university
    response_university = requests.get(f"{BASE_URL}/university")
    print("University:", response_university.json()["university"])


if __name__ == "__main__":
    main()
