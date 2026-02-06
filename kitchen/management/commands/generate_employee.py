import random
from datetime import date, timedelta

from django.core.management.base import BaseCommand
from kitchen.models import Employee, WorkLocation

class Command(BaseCommand):
    help = "Create dummy Employee objects in the database"

    def handle(self, *args, **kwargs):
        programme_department_data = [
            {
                "programme": "Academics & Research",
                "departments": [
                    "Academics & Research",
                    "Academic Office",
                    "Academic Outreach & Career Development",
                    "Library",
                    "Research Office"
                ]
            },
            {
                "programme": "Urban Practitioners’ Programme",
                "departments": ["Urban Practitioners’ Programme"]
            },
            {
                "programme": "Digital Blended Learning",
                "departments": ["Digital Blended Learning"]
            },
            {
                "programme": "Labs",
                "departments": [
                    "Environmental Lab",
                    "GeoSpatial Lab",
                    "IoT Lab",
                    "LTUEO (Long-Term Urban Ecological Observatory)",
                    "Media Lab",
                    "Sustainable Energy Lab",
                    "Urban Informatics Lab",
                    "Word Lab"
                ]
            },
            {
                "programme": "Operations",
                "departments": [
                    "Administration",
                    "Campus Development",
                    "Communications and Design",
                    "Finance & Accounts",
                    "Information Technology",
                    "Legal & Regulation",
                    "People Function",
                    "Resource Development",
                    "Senior Leadership"
                ]
            }
        ]
        names = [
            ("Anjali", "Singh"), ("Arjun", "Malhotra"), ("Sanya", "Kapoor"), ("Karan", "Mehta"), ("Isha", "Gupta"),
            ("Aditya", "Joshi"), ("Simran", "Kaur"), ("Neel", "Chatterjee"), ("Tara", "Nair"), ("Rohan", "Das"),
            ("Emily", "Clark"), ("Michael", "Brown"), ("Sophia", "Wilson"), ("David", "Johnson"), ("Emma", "Davis"),
            ("Liam", "Martinez"), ("Olivia", "Garcia"), ("Noah", "Rodriguez"), ("Ava", "Lopez"), ("Ethan", "Harris"),
            ("Ravi", "Kumar"), ("Neha", "Verma"), ("John", "Doe"), ("Priya", "Sharma"), ("Vikram", "Patel"), ("Meera", "Desai"),
            ("Amit", "Roy"), ("Kavita", "Chopra"), ("Rahul", "Sharma"), ("Lokesh", "Ojha")
        ]

        NUM_EMPLOYEES = 25
        work_locations = list(WorkLocation.objects.all())
        # work_location = WorkLocation.objects.first()
        # if not work_location:
        #     self.stdout.write(self.style.ERROR("No WorkLocation found in the database. Please add one first."))
        #     return

        created_count = 0
        for i in range(1, 2*NUM_EMPLOYEES + 1):
            first, last = random.choice(names)
            emp_id = f"EMP{i:03}"
            full_name = f"{first} {last}"
            email = f"{first.lower()}.{last.lower()}{i}@example.com"

            selected_programme = random.choice(programme_department_data)
            programme = selected_programme["programme"]
            function = random.choice(selected_programme["departments"])

            phone = f"9{random.randint(100000000, 999999999)}"
            joining_date = date.today() - timedelta(days=random.randint(30, 1000))
            is_active = random.choice([True, False])
            profile_image = ""

            # Check if employee_id or email already exist to avoid duplicates
            if Employee.objects.filter(employee_id=emp_id).exists() or Employee.objects.filter(email=email).exists():
                self.stdout.write(self.style.WARNING(f"Skipping duplicate employee id/email for {emp_id} / {email}"))
                continue

            employee = Employee(
                employee_id=emp_id,
                full_name=full_name,
                email=email,
                programme=programme,
                function=function,
                phone=phone,
                joining_date=joining_date,
                is_active=is_active,
                profile_image=profile_image,
                # work_location=work_location
                work_location=random.choice(work_locations)

            )
            employee.save()
            created_count += 1
            self.stdout.write(self.style.SUCCESS(f"Created Employee: {employee}"))

        self.stdout.write(self.style.SUCCESS(f"✅ Created {created_count} Employee objects."))
