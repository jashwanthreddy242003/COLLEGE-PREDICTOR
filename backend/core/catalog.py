SECTIONS = {
    "Overview": "College name|College code|Location|Affiliation|College type|Coeducation|Established|Autonomous|Address|Campus area|Website|Phone|Email|Map",
    "Courses & Fees": "Annual tuition|Four-year total|Admission fee|Examination fee|Laboratory fee|Boys hostel fee|Girls hostel fee|Mess charges|Transportation fee|Management quota|Scholarships|Reimbursement|Other charges",
    "Admissions": "Entrance exams|Eligibility|Seat intake|Branches",
    "Cutoffs": "Cutoff statement",
    "Placements": "Domestic highest|International highest|Average salary|Median salary|Placement percentage|Students placed|Recruiters|Internships",
    "Facilities": "Boys hostel|Girls hostel|Wi-Fi|Digital library|Computer labs|Department labs|Smart classrooms|AC classrooms|Auditorium|Seminar halls|Cafeteria|Gym|Indoor sports|Outdoor sports|Cricket ground|Basketball court|Medical facilities|Transportation|Parking|Banking|CCTV and security|Research centres|Incubation|Clubs and culture|Accessibility",
    "Rankings": "NIRF|NAAC grade|NAAC validity|NBA branches|AICTE approval|UGC recognition|Other rankings",
    "Reviews": "Overall rating|Academic rating|Faculty rating|Infrastructure rating|Placement rating|Hostel rating|Campus life rating|Advantages|Disadvantages|Review count|Review source",
    "Gallery": "Logo|Campus photos|Classroom photos|Laboratory photos|Hostel photos",
    "Brochures": "Brochure|Placement report|Fee order",
}
SECTIONS = {k: v.split("|") for k, v in SECTIONS.items()}
FIELDS = [(v, v) for fields in SECTIONS.values() for v in fields]
LINKS = {"Website", "Map", *SECTIONS["Gallery"], *SECTIONS["Brochures"]}
DATED = {
    *SECTIONS["Courses & Fees"],
    *SECTIONS["Placements"],
    "NIRF",
    "Seat intake",
    "Cutoff statement",
    "Branches",
}
