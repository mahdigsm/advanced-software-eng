from fastapi import FastAPI

app = FastAPI()


class StudentService:
    """Service class holding sample student information."""

    def __init__(self):
        self.name = "Mahdi Ghasemi"
        self.major = "Software Engineering"
        self.university = "Islamic Azad University"

    def get_name(self):
        return {"name": self.name}

    def get_major(self):
        return {"major": self.major}

    def get_university(self):
        return {"university": self.university}


student_service = StudentService()


@app.get("/name")
def get_name():
    return student_service.get_name()


@app.get("/major")
def get_major():
    return student_service.get_major()


@app.get("/university")
def get_university():
    return student_service.get_university()
