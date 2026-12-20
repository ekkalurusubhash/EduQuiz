from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password, verify_password
from app.models import ClassSubject, Question, User

SUBJECTS = {
    "Mathematics": "Numbers, patterns, shapes, and problem solving.",
    "Science": "Explore living things, materials, energy, and our planet.",
    "English": "Build reading, vocabulary, grammar, and writing skills.",
    "Social Studies": "Learn about people, places, history, and communities.",
    "Computer Science": "Practice digital literacy, logic, and computational thinking.",
}

SAMPLE_QUESTIONS = {
    "Mathematics": [
        ("What is 8 + 7?", ["13", "14", "15", "16"], "15", "Add the ones: 8 + 7 = 15.", "easy"),
        ("Which number is even?", ["13", "21", "34", "45"], "34", "Even numbers are divisible by 2.", "easy"),
        ("A rectangle is 6 cm long and 4 cm wide. What is its area?", ["10 cm²", "20 cm²", "24 cm²", "28 cm²"], "24 cm²", "Area = length × width = 6 × 4.", "medium"),
    ],
    "Science": [
        ("Which part of a plant absorbs most water from the soil?", ["Flower", "Leaf", "Root", "Stem"], "Root", "Roots absorb water and minerals from soil.", "easy"),
        ("Which state of matter has a fixed shape and a fixed volume?", ["Solid", "Liquid", "Gas", "Vapor"], "Solid", "Solids keep their shape and volume.", "easy"),
        ("Which gas do plants take in during photosynthesis?", ["Oxygen", "Carbon dioxide", "Nitrogen", "Hydrogen"], "Carbon dioxide", "Plants use carbon dioxide, water, and sunlight to make food.", "medium"),
    ],
    "English": [
        ("Choose the correctly spelled word.", ["Beautifull", "Beautiful", "Beutiful", "Beautifal"], "Beautiful", "Beautiful is spelled b-e-a-u-t-i-f-u-l.", "easy"),
        ("Which word is a noun in this sentence: “The bright moon glowed.”?", ["bright", "moon", "glowed", "the"], "moon", "A noun names a person, place, thing, or idea.", "easy"),
        ("Choose the best synonym for “rapid.”", ["Slow", "Quick", "Quiet", "Careful"], "Quick", "Rapid means happening or moving quickly.", "medium"),
    ],
    "Social Studies": [
        ("What is a map key used for?", ["To show map symbols", "To measure temperature", "To name the author", "To show the date"], "To show map symbols", "A map key explains the symbols used on a map.", "easy"),
        ("Which direction is opposite to north?", ["East", "West", "South", "North-east"], "South", "South is the opposite direction to north.", "easy"),
        ("What is a community?", ["A group of people living or working together", "A type of mountain", "A single building", "A kind of weather"], "A group of people living or working together", "Communities are groups connected by a shared place or interests.", "medium"),
    ],
    "Computer Science": [
        ("Which device is used to type text into a computer?", ["Monitor", "Keyboard", "Speaker", "Printer"], "Keyboard", "A keyboard is an input device for entering text.", "easy"),
        ("What is a step-by-step set of instructions called?", ["Algorithm", "Monitor", "Folder", "Browser"], "Algorithm", "An algorithm is a sequence of steps to solve a problem.", "easy"),
        ("Which of these is a strong password practice?", ["Use your name", "Reuse one password", "Use a long unique password", "Share it with friends"], "Use a long unique password", "Long, unique passwords are harder to guess and should not be shared.", "medium"),
    ],
}


def _base_questions_for_grade(class_level: int, subject: str) -> list[tuple[str, list[str], str, str, str]]:
    if subject == "Mathematics":
        if class_level <= 2:
            total = class_level + 9
            first = class_level + 3
            second = total - first
            return [
                (f"There are {first} birds on a fence and {second} more arrive. How many birds are there?", [str(total - 2), str(total - 1), str(total), str(total + 1)], str(total), "Add the two groups together.", "easy"),
                ("Which number comes immediately after 19?", ["18", "19", "20", "21"], "20", "Counting forward from 19 gives 20.", "easy"),
                ("How many sides does a triangle have?", ["2", "3", "4", "5"], "3", "A triangle has three straight sides.", "easy"),
            ]
        if class_level <= 5:
            product = class_level * 4
            return [
                (f"What is {class_level} × 4?", [str(product - 4), str(product - 2), str(product), str(product + 4)], str(product), f"{class_level} groups of 4 make {product}.", "easy"),
                ("Which fraction is equal to one half?", ["1/3", "2/4", "3/5", "2/3"], "2/4", "Two out of four equal parts make one half.", "medium"),
                ("A rectangle is 6 cm long and 4 cm wide. What is its area?", ["10 cm²", "20 cm²", "24 cm²", "28 cm²"], "24 cm²", "Area = length × width = 6 × 4.", "medium"),
            ]
        if class_level <= 8:
            value = (class_level - 5) * 12
            fraction = value * 3 // 4
            return [
                (f"What is three quarters of {value}?", [str(fraction - 3), str(fraction), str(fraction + 3), str(fraction + 6)], str(fraction), "Divide the number by 4, then multiply by 3.", "medium"),
                (f"Solve for x: 2x + {class_level} = {class_level * 3}.", [str(class_level - 1), str(class_level), str(class_level + 1), str(class_level * 2)], str(class_level), "Subtract the constant, then divide both sides by 2.", "medium"),
                ("What is the sum of the interior angles of a triangle?", ["90°", "180°", "270°", "360°"], "180°", "The three interior angles of every triangle add to 180 degrees.", "medium"),
            ]
        answer = class_level
        return [
            (f"Solve for x: 3x + {class_level} = {class_level * 4}.", [str(answer - 2), str(answer - 1), str(answer), str(answer + 1)], str(answer), "Subtract the constant and divide by the coefficient of x.", "medium"),
            ("What is the slope of y = 5x - 3?", ["-3", "3", "5", "-5"], "5", "In y = mx + b, the coefficient m is the slope.", "medium"),
            ("What is the probability of getting heads on a fair coin toss?", ["0", "1/4", "1/2", "1"], "1/2", "One of the two equally likely outcomes is heads.", "easy"),
        ]

    if subject == "Science":
        if class_level <= 3:
            return [
                ("Which part of a plant takes in water from the soil?", ["Flower", "Leaf", "Root", "Fruit"], "Root", "Roots take in water from the soil.", "easy"),
                ("Which of these is a living thing?", ["Stone", "Tree", "Chair", "Cloud"], "Tree", "A tree grows and needs water and sunlight.", "easy"),
                ("What do we call water when it becomes ice?", ["A solid", "A gas", "A shadow", "A liquid"], "A solid", "Ice is water in its solid state.", "easy"),
            ]
        if class_level <= 6:
            return [
                ("Which state of matter has a fixed shape and a fixed volume?", ["Solid", "Liquid", "Gas", "Vapor"], "Solid", "Solids keep their shape and volume.", "easy"),
                ("What is the main source of energy for Earth's water cycle?", ["The Sun", "The Moon", "Wind", "Soil"], "The Sun", "The Sun warms water and drives evaporation.", "medium"),
                ("In a simple food chain, which organism usually makes its own food?", ["Plant", "Fox", "Frog", "Eagle"], "Plant", "Green plants use sunlight to make food.", "medium"),
            ]
        return [
            ("Which gas do plants take in during photosynthesis?", ["Oxygen", "Carbon dioxide", "Nitrogen", "Hydrogen"], "Carbon dioxide", "Plants use carbon dioxide, water, and sunlight to make food.", "medium"),
            ("What is the change from liquid water to water vapor called?", ["Condensation", "Evaporation", "Freezing", "Melting"], "Evaporation", "Evaporation changes a liquid into a gas at its surface.", "medium"),
            ("Which cell structure contains most of a cell's genetic material?", ["Nucleus", "Cell wall", "Ribosome", "Vacuole"], "Nucleus", "The nucleus contains most of the cell's DNA.", "hard"),
        ]

    if subject == "English":
        if class_level <= 3:
            return [
                ("Which word names an animal?", ["Run", "Happy", "Rabbit", "Blue"], "Rabbit", "Rabbit is a naming word for an animal.", "easy"),
                ("Choose the correctly spelled word.", ["Frend", "Friend", "Freind", "Friand"], "Friend", "Friend is spelled f-r-i-e-n-d.", "easy"),
                ("Which word rhymes with “light”?", ["Late", "Night", "Lot", "Let"], "Night", "Light and night have the same ending sound.", "easy"),
            ]
        if class_level <= 6:
            return [
                ("Which word is a noun in this sentence: “The bright moon glowed.”?", ["bright", "moon", "glowed", "the"], "moon", "A noun names a person, place, thing, or idea.", "easy"),
                ("Choose the best synonym for “rapid.”", ["Slow", "Quick", "Quiet", "Careful"], "Quick", "Rapid means happening or moving quickly.", "medium"),
                ("Choose the correct past-tense verb: “Yesterday, we ___ to the library.”", ["go", "goes", "went", "going"], "went", "Went is the past tense of go.", "medium"),
            ]
        return [
            ("Which word is the adverb in: “Mira carefully opened the letter.”?", ["Mira", "carefully", "opened", "letter"], "carefully", "Carefully describes how the action was performed.", "medium"),
            ("Choose the correct subject-verb agreement.", ["The group are ready.", "The group is ready.", "The group be ready.", "The group were ready."], "The group is ready.", "Group is a singular collective noun in this sentence.", "medium"),
            ("Which sentence uses a semicolon correctly?", ["I was tired; I went to bed early.", "I; was tired I went to bed early.", "I was; tired, I went to bed early.", "I was tired I; went to bed early."], "I was tired; I went to bed early.", "A semicolon can join two closely related independent clauses.", "hard"),
        ]

    if subject == "Social Studies":
        if class_level <= 3:
            return [
                ("Which direction is opposite to north?", ["East", "West", "South", "North-east"], "South", "South is the opposite direction to north.", "easy"),
                ("What does a globe show?", ["A model of Earth", "A calendar", "A kind of weather", "A city street"], "A model of Earth", "A globe is a round model of our planet.", "easy"),
                ("Which of these is a community helper?", ["Doctor", "Mountain", "River", "Cloud"], "Doctor", "Doctors help care for people in a community.", "easy"),
            ]
        if class_level <= 6:
            return [
                ("What is a map key used for?", ["To show map symbols", "To measure temperature", "To name the author", "To show the date"], "To show map symbols", "A map key explains the symbols used on a map.", "easy"),
                ("What is a community?", ["A group of people living or working together", "A type of mountain", "A single building", "A kind of weather"], "A group of people living or working together", "Communities are groups connected by a shared place or interests.", "medium"),
                ("Which imaginary line divides Earth into Northern and Southern Hemispheres?", ["Equator", "Prime Meridian", "Tropic of Cancer", "Arctic Circle"], "Equator", "The Equator is at zero degrees latitude.", "medium"),
            ]
        return [
            ("What is one main purpose of a constitution?", ["To set out principles for governing a country", "To forecast daily weather", "To record every election speech", "To create maps"], "To set out principles for governing a country", "A constitution establishes a country's fundamental rules and institutions.", "medium"),
            ("Which line of latitude is at 0 degrees?", ["Equator", "Prime Meridian", "Tropic of Capricorn", "Arctic Circle"], "Equator", "The Equator is the reference line for latitude.", "easy"),
            ("What does “primary source” mean in history?", ["Evidence created during the time being studied", "A modern summary only", "A fictional story", "A future prediction"], "Evidence created during the time being studied", "Primary sources are direct evidence from the historical period.", "hard"),
        ]

    if subject == "Computer Science":
        if class_level <= 3:
            return [
                ("Which device is used to type text into a computer?", ["Monitor", "Keyboard", "Speaker", "Printer"], "Keyboard", "A keyboard is an input device for entering text.", "easy"),
                ("Which device lets you point and click on the screen?", ["Mouse", "Printer", "Speaker", "Microphone"], "Mouse", "A mouse helps move the pointer and select items.", "easy"),
                ("Which part of a computer displays pictures and words?", ["Monitor", "Keyboard", "Mouse", "Cable"], "Monitor", "A monitor displays the computer's visual output.", "easy"),
            ]
        if class_level <= 6:
            return [
                ("What is a step-by-step set of instructions called?", ["Algorithm", "Monitor", "Folder", "Browser"], "Algorithm", "An algorithm is a sequence of steps to solve a problem.", "easy"),
                ("Which of these is an input device?", ["Keyboard", "Monitor", "Speaker", "Projector"], "Keyboard", "A keyboard sends data into a computer.", "medium"),
                ("What does a loop do in a program?", ["Repeats instructions", "Deletes every file", "Turns off the screen", "Changes a keyboard"], "Repeats instructions", "A loop repeats a set of instructions, often while a condition is true.", "medium"),
            ]
        return [
            ("Which of these is a strong password practice?", ["Use your name", "Reuse one password", "Use a long unique password", "Share it with friends"], "Use a long unique password", "Long, unique passwords are harder to guess and should not be shared.", "easy"),
            ("What does a Boolean value represent?", ["True or false", "A decimal number only", "A sound file", "A keyboard shortcut"], "True or false", "Boolean values represent one of two logical states.", "medium"),
            ("Which structure is best for checking a condition and choosing a branch?", ["If/else statement", "Comment", "String literal", "File extension"], "If/else statement", "An if/else statement selects a path based on a condition.", "medium"),
        ]

    return SAMPLE_QUESTIONS[subject]


SUPPLEMENTAL_QUESTIONS = {
    "primary": {
        "Mathematics": [
            ("What is 9 + 6?", ["13", "14", "15", "16"], "15", "Add six to nine to get fifteen.", "easy"),
            ("What is 14 - 5?", ["7", "8", "9", "10"], "9", "Take five away from fourteen.", "easy"),
            ("Which number is greater?", ["27", "32", "23", "29"], "32", "Thirty-two is the greatest number shown.", "easy"),
            ("How many sides does a square have?", ["3", "4", "5", "6"], "4", "A square has four equal sides.", "easy"),
            ("What number comes next: 2, 4, 6, 8, …?", ["9", "10", "11", "12"], "10", "The pattern adds two each time.", "easy"),
            ("How many minutes are in one hour?", ["30", "45", "60", "100"], "60", "One hour has sixty minutes.", "easy"),
            ("There are 3 apples in each of 4 bags. How many apples are there?", ["7", "10", "12", "14"], "12", "Four groups of three make twelve.", "easy"),
        ],
        "Science": [
            ("Which sense organ helps us hear sounds?", ["Eyes", "Ears", "Nose", "Skin"], "Ears", "We hear sounds with our ears.", "easy"),
            ("What do plants need from sunlight to grow?", ["Light", "Plastic", "Sand", "Smoke"], "Light", "Plants use light to make their food and grow.", "easy"),
            ("Which animal lives in water?", ["Camel", "Fish", "Cat", "Hen"], "Fish", "Fish live in water and use gills to breathe.", "easy"),
            ("What is the Sun?", ["A star", "A planet", "A cloud", "A mountain"], "A star", "The Sun is the star at the centre of our solar system.", "easy"),
            ("Which material is attracted to a magnet?", ["Paper", "Wood", "Iron", "Glass"], "Iron", "Iron is a magnetic material.", "easy"),
            ("What do we call water falling from clouds?", ["Rain", "Dust", "Steam", "Wind"], "Rain", "Rain is water that falls from clouds.", "easy"),
            ("Which part of the body pumps blood?", ["Lungs", "Heart", "Stomach", "Brain"], "Heart", "The heart pumps blood around the body.", "easy"),
        ],
        "English": [
            ("Which word is a naming word (noun)?", ["Jump", "Green", "School", "Quickly"], "School", "A school is a place, so it is a noun.", "easy"),
            ("Choose the opposite of “hot.”", ["Warm", "Cold", "Bright", "Dry"], "Cold", "Cold is the opposite of hot.", "easy"),
            ("Which word is an action word?", ["Run", "Soft", "Pencil", "Blue"], "Run", "Run names an action.", "easy"),
            ("Choose the correct plural of “box.”", ["Boxs", "Boxes", "Boxies", "Box"], "Boxes", "Add -es to form the plural of box.", "easy"),
            ("Which punctuation mark ends a question?", [".", "?", "!", ","], "?", "A question mark ends a question.", "easy"),
            ("Choose the describing word: “a tall tree.”", ["a", "tall", "tree", "the"], "tall", "Tall describes the tree.", "easy"),
            ("Choose the correct word: “___ going to the park.”", ["Their", "There", "They’re", "Them"], "They’re", "They’re means “they are.”", "easy"),
        ],
        "Social Studies": [
            ("Which direction does the Sun appear to rise from?", ["North", "South", "East", "West"], "East", "The Sun appears to rise in the east.", "easy"),
            ("Which is a natural source of water?", ["River", "Road", "School", "Bridge"], "River", "A river is a natural water body.", "easy"),
            ("What does a traffic light’s red signal mean?", ["Go", "Stop", "Turn left", "Walk faster"], "Stop", "Red tells road users to stop.", "easy"),
            ("Which is a national symbol of India?", ["Tiger", "Penguin", "Kangaroo", "Polar bear"], "Tiger", "The Bengal tiger is India's national animal.", "easy"),
            ("What is a person who grows crops called?", ["Farmer", "Pilot", "Dentist", "Sailor"], "Farmer", "Farmers grow crops and care for farmland.", "easy"),
            ("Which place is used to send and receive letters?", ["Post office", "Playground", "Hospital", "Museum"], "Post office", "A post office handles letters and parcels.", "easy"),
            ("Which season is usually the coldest in many parts of India?", ["Summer", "Winter", "Monsoon", "Spring"], "Winter", "Winter is generally the coldest season.", "easy"),
        ],
        "Computer Science": [
            ("Which device shows words and pictures from a computer?", ["Monitor", "Mouse", "Keyboard", "Microphone"], "Monitor", "A monitor displays the computer's output.", "easy"),
            ("Which key makes a space between words?", ["Shift", "Space bar", "Escape", "Enter"], "Space bar", "The space bar inserts a blank space.", "easy"),
            ("What should you do before opening a link from a stranger?", ["Ask a trusted adult", "Share your password", "Click quickly", "Post your address"], "Ask a trusted adult", "A trusted adult can help check whether a link is safe.", "easy"),
            ("Which one is used to move the pointer on a computer?", ["Mouse", "Printer", "Speaker", "Screen"], "Mouse", "A mouse controls the on-screen pointer.", "easy"),
            ("What is a computer program?", ["Instructions for a computer", "A kind of chair", "A paper notebook", "A power cable"], "Instructions for a computer", "A program is a set of instructions a computer follows.", "easy"),
            ("Which device can print a page on paper?", ["Printer", "Keyboard", "Webcam", "Mouse"], "Printer", "A printer produces a paper copy.", "easy"),
            ("Which is private information you should not share online?", ["Home address", "Favourite fruit", "A story title", "A public song"], "Home address", "Keep personal details like your home address private.", "easy"),
        ],
    },
    "secondary": {
        "Mathematics": [
            ("What is 25% of 80?", ["10", "15", "20", "25"], "20", "One quarter of eighty is twenty.", "medium"),
            ("Simplify the ratio 12:18.", ["2:3", "3:2", "4:9", "6:5"], "2:3", "Divide both terms by their greatest common factor, 6.", "medium"),
            ("What is the perimeter of a rectangle with length 9 cm and width 4 cm?", ["13 cm", "26 cm", "36 cm", "18 cm"], "26 cm", "Perimeter is 2 × (9 + 4) = 26 cm.", "medium"),
            ("Solve: 3x = 21.", ["6", "7", "8", "9"], "7", "Divide both sides by three.", "medium"),
            ("What is the square root of 144?", ["10", "11", "12", "14"], "12", "Twelve multiplied by twelve is 144.", "medium"),
            ("A triangle has angles 50° and 60°. What is its third angle?", ["60°", "70°", "80°", "90°"], "70°", "Triangle angles add to 180°; 180° - 50° - 60° = 70°.", "medium"),
            ("What is the mean of 4, 6, and 8?", ["5", "6", "7", "8"], "6", "The mean is (4 + 6 + 8) ÷ 3 = 6.", "medium"),
        ],
        "Science": [
            ("Which process do green plants use to make glucose?", ["Photosynthesis", "Digestion", "Respiration", "Fermentation"], "Photosynthesis", "Photosynthesis uses light energy to make glucose.", "medium"),
            ("What is the SI unit of force?", ["Joule", "Newton", "Watt", "Pascal"], "Newton", "Force is measured in newtons (N).", "medium"),
            ("Which gas is released during photosynthesis?", ["Oxygen", "Nitrogen", "Methane", "Hydrogen"], "Oxygen", "Oxygen is released when plants photosynthesise.", "medium"),
            ("Which particle has a negative electric charge?", ["Proton", "Neutron", "Electron", "Nucleus"], "Electron", "Electrons carry a negative charge.", "medium"),
            ("What is the boiling point of pure water at sea level?", ["0°C", "50°C", "100°C", "150°C"], "100°C", "Pure water boils at about 100°C at standard atmospheric pressure.", "easy"),
            ("Which organ filters waste from the blood to make urine?", ["Kidney", "Liver", "Heart", "Lung"], "Kidney", "The kidneys filter waste products from the blood.", "medium"),
            ("What type of energy is stored in a stretched spring?", ["Elastic potential energy", "Sound energy", "Light energy", "Nuclear energy"], "Elastic potential energy", "A stretched spring stores elastic potential energy.", "medium"),
        ],
        "English": [
            ("Which part of speech modifies a verb?", ["Adverb", "Noun", "Pronoun", "Article"], "Adverb", "An adverb can describe how, when, or where a verb acts.", "medium"),
            ("Choose the correct passive form: “The team won the match.”", ["The match was won by the team.", "The match won the team.", "The team was won by the match.", "The match is win by the team."], "The match was won by the team.", "The object becomes the subject in the passive voice.", "medium"),
            ("Which word is a conjunction?", ["Although", "Bright", "Quickly", "Garden"], "Although", "Although joins clauses and expresses contrast.", "medium"),
            ("Choose the correctly punctuated direct speech.", ["Ravi said, “I am ready.”", "Ravi said “I am ready”.", "Ravi said, I am ready.", "Ravi said; “I am ready”"], "Ravi said, “I am ready.”", "Use a comma before quoted speech and place punctuation inside the quote.", "medium"),
            ("What is the past participle of “write”?", ["Wrote", "Written", "Writing", "Writes"], "Written", "Written is the past participle of write.", "medium"),
            ("Which sentence uses a comparative adjective correctly?", ["This route is shorter than that one.", "This route is shortest than that one.", "This route is more short that one.", "This route is short than that one."], "This route is shorter than that one.", "Use the comparative form “shorter” when comparing two things.", "medium"),
            ("Choose the correct article: “She is ___ honest student.”", ["a", "an", "the", "no article"], "an", "Use “an” before a vowel sound; honest begins with a silent h.", "medium"),
        ],
        "Social Studies": [
            ("What is the main purpose of the Preamble to the Constitution of India?", ["It states the Constitution's guiding ideals", "It lists every village", "It sets daily market prices", "It describes the monsoon"], "It states the Constitution's guiding ideals", "The Preamble introduces the Constitution's values and objectives.", "medium"),
            ("Which imaginary line is at 0° longitude?", ["Equator", "Prime Meridian", "Tropic of Cancer", "Arctic Circle"], "Prime Meridian", "The Prime Meridian is the reference line for longitude.", "medium"),
            ("Which level of government generally manages local municipal services in a city?", ["Local government", "International Court", "State legislature only", "Central bank"], "Local government", "Urban local bodies manage many civic services in cities.", "medium"),
            ("What does “sustainable development” aim to balance?", ["Present needs and future generations' needs", "Only industrial output", "Only short-term profit", "Only population growth"], "Present needs and future generations' needs", "Sustainable development considers long-term social, economic, and environmental needs.", "medium"),
            ("Which type of map shows land heights and relief?", ["Physical map", "Political map", "Road map", "Weather chart"], "Physical map", "Physical maps show natural features such as relief and elevation.", "medium"),
            ("What is the broad purpose of a legislature?", ["To make laws", "To conduct weather forecasts", "To print currency only", "To run private companies"], "To make laws", "A legislature debates and makes laws.", "medium"),
            ("What is a primary historical source?", ["Evidence created during the period being studied", "A modern summary only", "A fictional future story", "A dictionary entry for a current word"], "Evidence created during the period being studied", "Primary sources provide direct evidence from a historical period.", "medium"),
        ],
        "Computer Science": [
            ("What is the binary representation of decimal 5?", ["100", "101", "110", "111"], "101", "Five equals four plus one, or 101 in binary.", "medium"),
            ("Which control structure repeats a block of instructions?", ["Loop", "Variable", "Comment", "Constant"], "Loop", "A loop repeats instructions while a condition or count allows.", "medium"),
            ("What does HTML primarily define?", ["The structure of web pages", "A computer's power supply", "A database password", "A network cable"], "The structure of web pages", "HTML describes the structure and content of web pages.", "medium"),
            ("Which data type represents true or false?", ["Boolean", "String", "Float", "Character"], "Boolean", "Boolean values represent logical true/false states.", "medium"),
            ("What is an algorithm?", ["A finite sequence of steps to solve a problem", "A physical storage device", "A type of monitor", "A network address"], "A finite sequence of steps to solve a problem", "An algorithm describes ordered steps for solving a problem.", "medium"),
            ("Which practice best protects an online account?", ["Use a unique strong password and enable two-factor authentication", "Reuse a short password", "Share login details with friends", "Disable all security updates"], "Use a unique strong password and enable two-factor authentication", "Unique passwords and a second verification factor improve account security.", "medium"),
            ("What does a database primary key do?", ["Uniquely identifies each record", "Encrypts every web page", "Sorts files by colour", "Measures network speed"], "Uniquely identifies each record", "A primary key uniquely identifies a row in a table.", "medium"),
        ],
    },
}


def questions_for_grade(class_level: int, subject: str) -> list[tuple[str, list[str], str, str, str]]:
    base = _base_questions_for_grade(class_level, subject)
    band = "primary" if class_level <= 5 else "secondary"
    return base + SUPPLEMENTAL_QUESTIONS[band][subject]


def seed_database(db: Session) -> None:
    admin = db.scalar(select(User).where(User.email == "admin@brightclass.com"))
    if admin is None:
        db.add(
            User(
                name="Quiz Administrator",
                email="admin@brightclass.com",
                password_hash=hash_password(settings.admin_password),
                role="admin",
            )
        )
    elif not verify_password(settings.admin_password, admin.password_hash):
        admin.password_hash = hash_password(settings.admin_password)

    if not db.scalar(select(User.id).where(User.email == "student@brightclass.com")):
        db.add(
            User(name="Demo Student", email="student@brightclass.com", password_hash=hash_password("Student123!"), role="student", class_level=5)
        )

    for level in range(1, 11):
        for name, description in SUBJECTS.items():
            subject = db.scalar(select(ClassSubject).where(ClassSubject.class_level == level, ClassSubject.name == name))
            if subject is None:
                subject = ClassSubject(class_level=level, name=name, description=description)
                db.add(subject)
                db.flush()
            existing_prompts = set(db.scalars(select(Question.prompt).where(Question.subject_id == subject.id)).all())
            for prompt, options, correct, explanation, difficulty in questions_for_grade(level, name):
                if prompt not in existing_prompts:
                    db.add(
                        Question(
                            subject_id=subject.id,
                            prompt=prompt,
                            options=options,
                            correct_answer=correct,
                            explanation=explanation,
                            difficulty=difficulty,
                        )
                    )
    db.commit()
