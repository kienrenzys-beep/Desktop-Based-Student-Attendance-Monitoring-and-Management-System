from person import Person

class Student(Person):
    def __init__(self, student_id, name, course, year, section_id=None):
        super().__init__(name)
        self.student_id = student_id
        self.course = course
        self.year = year
        self.section_id = section_id

    def display_info(self):
        return (f"{self.student_id} - {self.name} "
                f"({self.course}, Year {self.year})")