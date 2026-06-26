import asyncio
from datetime import time

from sqlalchemy import select

from .database import AsyncSessionLocal
from .models.models import Course, CourseSchedule, University

UNIVERSITIES = [
    {
        "name": "Pontifícia Universidade Católica de Minas Gerais",
        "short_label": "PUC Minas",
        "courses": [
            {
                "short_label": "ESW",
                "name": "Engenharia de Software",
                "teacher": "Profa. Maria Silva",
                "location": "Campus Lourdes - Prédio 4",
                "latitude": -19.9303857,
                "longitude": -43.9152174,
                "schedules": [("MONDAY", "08:00", "10:00"), ("WEDNESDAY", "08:00", "22:00")],
            },
            {
                "short_label": "SDCN",
                "name": "Sistemas Distribuídos e Computação em Nuvem",
                "teacher": "Prof. Ricardo Carlini",
                "location": "Campus Lourdes - Prédio 4",
                "latitude": -19.9303857,
                "longitude": -43.9152174,
                "schedules": [("MONDAY", "10:40", "12:20"), ("WEDNESDAY", "10:40", "12:20")],
            },
            {
                "short_label": "SI",
                "name": "Sistemas de Informação",
                "teacher": "Prof. João Pereira",
                "location": "Campus Lourdes - Prédio 8",
                "latitude": -19.9303857,
                "longitude": -43.9152174,
                "schedules": [("TUESDAY", "13:00", "15:00")],
            },
            {
                "short_label": "DIR",
                "name": "Direito",
                "teacher": "Profa. Ana Costa",
                "location": "Campus Lourdes - Prédio 1",
                "latitude": -19.9303857,
                "longitude": -43.9152174,
                "schedules": [("THURSDAY", "19:00", "21:00")],
            },
        ],
    },
    {
        "name": "Universidade Federal de Minas Gerais",
        "short_label": "UFMG",
        "courses": [
            {
                "short_label": "CC",
                "name": "Ciência da Computação",
                "teacher": "Prof. Carlos Almeida",
                "location": "Campus Pampulha - ICEx",
                "latitude": -19.8692,
                "longitude": -43.9695,
                "schedules": [("MONDAY", "14:00", "16:00"), ("WEDNESDAY", "14:00", "16:00")],
            },
            {
                "short_label": "EE",
                "name": "Engenharia Elétrica",
                "teacher": "Profa. Fernanda Lima",
                "location": "Campus Pampulha - Escola de Engenharia",
                "latitude": -19.8692,
                "longitude": -43.9695,
                "schedules": [("TUESDAY", "08:00", "10:00")],
            },
            {
                "short_label": "MED",
                "name": "Medicina",
                "teacher": "Prof. Ricardo Souza",
                "location": "Campus Saúde - Faculdade de Medicina",
                "latitude": -19.9367,
                "longitude": -43.9387,
                "schedules": [("FRIDAY", "07:00", "11:00")],
            },
        ],
    },
]


async def seed():
    async with AsyncSessionLocal() as db:
        for uni_data in UNIVERSITIES:
            result = await db.execute(
                select(University).where(University.name == uni_data["name"])
            )
            university = result.scalar_one_or_none()
            if university is None:
                university = University(
                    name=uni_data["name"], short_label=uni_data["short_label"]
                )
                db.add(university)
                await db.flush()

            for course_data in uni_data["courses"]:
                result = await db.execute(
                    select(Course).where(
                        Course.university_id == university.id,
                        Course.short_label == course_data["short_label"],
                    )
                )
                course = result.scalar_one_or_none()
                if course is not None:
                    continue

                course = Course(
                    short_label=course_data["short_label"],
                    name=course_data["name"],
                    teacher=course_data["teacher"],
                    location=course_data["location"],
                    latitude=course_data["latitude"],
                    longitude=course_data["longitude"],
                    university_id=university.id,
                )
                db.add(course)
                await db.flush()

                for day, starts_at, ends_at in course_data["schedules"]:
                    db.add(
                        CourseSchedule(
                            course_id=course.id,
                            day=day,
                            starts_at=time.fromisoformat(starts_at),
                            ends_at=time.fromisoformat(ends_at),
                        )
                    )

        await db.commit()
    print("Seed completed.")


if __name__ == "__main__":
    asyncio.run(seed())
