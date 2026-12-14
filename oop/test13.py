from person import Person
from student import Student

p = Person("Ana")
s = Student("2502234", "Almaden, Ken Alexander L.", "BSIT", 2)

print(p.display_info())
print(s.display_info())

assert p.display_info() == "Name: Ana"
assert s.display_info() == "2502234 - Almaden, Ken Alexander L. (BSIT, Year 2)"
print("Test 13: PASS")