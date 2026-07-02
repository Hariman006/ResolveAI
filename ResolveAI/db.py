import sqlite3
import os
import random
from datetime import datetime, timedelta

DB_FILE = "complaints.db"

def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS log_details (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            mobile TEXT NOT NULL,
            email TEXT NOT NULL,
            address TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Create complaints table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            petition_code TEXT UNIQUE NOT NULL,
            user_id TEXT NOT NULL,
            filename TEXT NOT NULL,
            text_content TEXT NOT NULL,
            department TEXT NOT NULL,
            upload_time TIMESTAMP NOT NULL,
            incharge TEXT NOT NULL,
            priority TEXT NOT NULL,
            progress INTEGER DEFAULT 1,
            expected_days REAL DEFAULT 7.0,
            duplicate_of TEXT,
            suggested_resolution TEXT,
            gov_scheme TEXT,
            required_docs TEXT,
            sentiment_score REAL DEFAULT 0.0,
            urgency_score REAL DEFAULT 0.0,
            town TEXT
        )
    """)
    
    # Create chat messages table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            petition_code TEXT NOT NULL,
            sender TEXT NOT NULL,
            message TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (petition_code) REFERENCES complaints(petition_code)
        )
    """)
    
    # Create circulars table for RAG
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS circulars (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            department TEXT NOT NULL,
            content TEXT NOT NULL,
            category TEXT NOT NULL
        )
    """)
    
    conn.commit()
    
    # Check if database is empty to seed it
    cursor.execute("SELECT COUNT(*) FROM complaints")
    if cursor.fetchone()[0] == 0:
        seed_data(conn)
        
    conn.close()

# Seeding detailed data
def seed_data(conn):
    cursor = conn.cursor()
    
    # Seed standard users
    users = [
        ("Hari Prasad", "hari", "password123", "9876543210", "hari@gmail.com", "12, Gandhi Nagar, Chennai"),
        ("Meera Krishnan", "meera", "password123", "9876543211", "meera@gmail.com", "45, Temple Road, Coimbatore"),
        ("Senthil Kumar", "senthil", "password123", "9876543212", "senthil@gmail.com", "7, Lake View St, Salem"),
        ("Anitha Raj", "anitha", "password123", "9876543213", "anitha@gmail.com", "88, Bypass Road, Madurai"),
        ("John David", "john", "password123", "9876543214", "john@gmail.com", "3, North Avenue, Vellore")
    ]
    
    for name, uname, pwd, mob, email, addr in users:
        try:
            cursor.execute("""
                INSERT INTO log_details (name, username, password, mobile, email, address)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (name, uname, pwd, mob, email, addr))
        except sqlite3.IntegrityError:
            pass

    # Department details map (Name -> Incharge Name, ID)
    department_incharge = {
        "Adi Dravidar and Tribal Welfare Department (ADW)": ("Amit Sharma", "ADW001"),
        "Agriculture and Farmers Welfare Department (AGRI)": ("Priya Singh", "AGRI002"),
        "Animal Husbandry and Dairying and Fisheries and Fishermen Welfare Department (AHFISH)": ("Rahul Verma", "AHFISH003"),
        "BC MBC and Minorities Welfare Department (BCMBC)": ("Sneha Gupta", "BCMBC004"),
        "Co-operation Food and Consumer Protection Department (FOODCO)": ("Vikram Patel", "FOODCO005"),
        "Commercial Taxes and Registration Department (CTREG)": ("Anjali Rao", "CTREG006"),
        "Energy Department (ENERGY)": ("Kiran Desai", "ENERGY007"),
        "Environment Climate Change and Forests Department (ENVFOR)": ("Ravi Kumar", "ENVFOR008"),
        "Finance Department (FIN)": ("Neha Joshi", "FIN009"),
        "Handlooms Handicrafts Textiles and Khadi Department (HHTK)": ("Suresh Menon", "HHTK010"),
        "Health and Family Welfare Department (HEALTH)": ("Dr. Anil Kapoor", "HEALTH011"),
        "Higher Education Department (HIGHEDU)": ("Prof. Meera Nair", "HIGHEDU012"),
        "Highways and Minor Ports Department (HWY)": ("Arjun Reddy", "HWY013"),
        "Human Resources Management Department (PAR)": ("Shalini Iyer", "PAR014"),
        "Home Prohibition and Excise Department (HOMEEXC)": ("Inspector Rajesh", "HOMEEXC015"),
        "Housing and Urban Development Department (HUD)": ("Deepak Shah", "HUD016"),
        "Industries Department (IND)": ("Manish Aggarwal", "IND017"),
        "Information Technology Department (IT)": ("Sonia Malhotra", "IT018"),
        "Labour Welfare and Skill Development Department (LBREMP)": ("Vivek Chawla", "LBREMP019"),
        "Law Department (LAW)": ("Advocate Priyanka", "LAW020"),
        "Legislative Assembly Department (LEGIS)": ("MLA Sanjay", "LEGIS021"),
        "Micro Small and Medium Enterprises Department (MSME)": ("Rohit Bansal", "MSME022"),
        "Municipal Administration and Water Supply Department (MAWS)": ("Officer Lakshmi", "MAWS023"),
        "Public Elections Department (ELECTION)": ("Election Officer Vinod", "ELECTION024"),
        "Public Department (PUBLIC)": ("Clerk Ramesh", "PUBLIC025"),
        "Public Works Department (PWD)": ("Engineer Suman", "PWD026"),
        "Revenue and Disaster Management Department (REV)": ("Collector Aruna", "REV027"),
        "Rural Development and Panchayat Raj Department (RDPR)": ("Panchayat Head Mohan", "RDPR028"),
        "School Education Department (SCHOOL)": ("Principal Geeta", "SCHOOL029"),
        "Social Welfare and Women Empowerment Department (SWNM)": ("Officer Shanti", "SWNM030"),
        "Tamil Dev. and Information Department (TAMINF)": ("Director Karthik", "TAMINF031"),
        "Tourism Culture and Religious Endowments Department (TOURCUL)": ("Curator Anil", "TOURCUL032"),
        "Transport Department (TRANS)": ("Transport Officer Sunil", "TRANS033"),
        "Welfare of Differently Abled Persons (DIFFABLE)": ("Coordinator Rekha", "DIFFABLE034"),
        "Youth Welfare and Sports Development Department (YOUTHSP)": ("Coach Vikram", "YOUTHSP035"),
        "Water Resources Department (WRD)": ("Engineer Priya", "WRD036"),
        "Planning Development Department (PLGDEV)": ("Planner Rohan", "PLGDEV037"),
        "Special Programme Implementation (SPI)": ("Coordinator Nisha", "SPI038")
    }

    # Templates for generating realistic complaints
    templates = [
        {
            "dept": "Municipal Administration and Water Supply Department (MAWS)",
            "texts": [
                "Dear Sir, There is a severe drinking water shortage in Anna Nagar street for the past 20 days. Pipeline is leaked and water gets mixed with sewage. We need immediate pipeline repair and water tanker supply.",
                "Garbage is not collected for a week near Velachery main road. Bad smell is spreading, breeding mosquitoes and causing fever among kids. Please send the municipal truck to clear this dump.",
                "Streetlights are not working in Tambaram area, Gandhi Street. It has become pitch dark after 6 PM, leading to chain snatching incidents. Please install new LED bulbs immediately.",
                "Water supply pressure is extremely low in T. Nagar block B. We get only muddy water for 10 minutes a day. Please inspect the reservoir pumping station."
            ],
            "scheme": "Jal Jeevan Mission",
            "docs": "Aadhaar Card, Tax Receipt, Resident Proof"
        },
        {
            "dept": "Water Resources Department (WRD)",
            "texts": [
                "The irrigation canal in Munnur village is blocked with silt and weeds. Farmers are unable to get water for paddy fields. Please desilt the canal before crop season ends.",
                "Water level in the local dam is overflowing and the flood discharge gates are jammed. This poses a major flood threat to surrounding farmlands. Kindly repair the gates.",
                "Heavy soil erosion on the banks of Palar river near Kanchipuram is weakening the bunds. If it breaks during monsoon, village will drown. Bund reinforcement is urgently needed.",
                "Illegal sand mining is taking place in Cauvery riverbed. This is depleting groundwater tables drastically. Requesting deployment of river police patrol."
            ],
            "scheme": "Dam Rehabilitation and Improvement Project (DRIP)",
            "docs": "Land Ownership Document, Chitta Adangal, Aadhaar Card"
        },
        {
            "dept": "Revenue and Disaster Management Department (REV)",
            "texts": [
                "I applied for E-Patta transfer for my agricultural land 3 months ago at the Taluk office. No action has been taken. The VAO is delaying it without reason.",
                "Heavy rainfall destroyed our huts and houses in Cuddalore district. We need emergency disaster relief, food packets, and financial compensation promised by government.",
                "Requesting income certificate for my daughter's scholarship. The online portal keeps rejecting it saying documents incomplete, though I uploaded everything. Please clear it.",
                "Encroachment on government public land by local vendors is blocking the main pathway in Madurai. Please conduct a land survey and evict the illegal shops."
            ],
            "scheme": "State Disaster Response Fund (SDRF)",
            "docs": "Land Deed, VAO Survey Report, Aadhaar Card, Passport Photo"
        },
        {
            "dept": "Energy Department (ENERGY)",
            "texts": [
                "Frequent power cuts in Erode industrial area are causing massive production losses. Electricity goes off 5-6 times daily. Transformer seems overloaded.",
                "I received an abnormally high electricity bill of Rs 45,000 this month. My average usage is only Rs 1,500. There must be a faulty meter reading. Please check.",
                "Agriculture power line connection is delayed. I applied for free power scheme 1 year ago, paid registration fee, but no line has been drawn to my well yet.",
                "Live electric wire is dangling dangerously close to the public street near school in Trichy. This is a life threat to children. Please fix it immediately."
            ],
            "scheme": "TANGEDCO Agriculture Free Power Scheme",
            "docs": "EB Meter Bill, Identity Proof, Application Receipt"
        },
        {
            "dept": "Agriculture and Farmers Welfare Department (AGRI)",
            "texts": [
                "Our groundnut crops were completely destroyed by pests this year. We applied for crop insurance scheme (PMFBY) but the claim payout is not credited to bank account.",
                "Subsidized organic fertilizer and seeds are out of stock at the primary agricultural cooperative bank in Salem. Farmers are forced to buy at high market rates.",
                "Requesting subsidy for installing drip irrigation system in my coconut grove. The application is pending with the block horticulture officer for 6 months.",
                "Heavy rains damaged our standing sugarcane crop. We need compensation for crop loss immediately to pay back crop loans."
            ],
            "scheme": "Pradhan Mantri Fasal Bima Yojana (PMFBY)",
            "docs": "Adangal Extract, Crop Damage Photos, Bank Passbook, Aadhaar"
        },
        {
            "dept": "Health and Family Welfare Department (HEALTH)",
            "texts": [
                "The government primary health center in our village lacks basic emergency medicines. There is no doctor available after 2 PM, leaving patients stranded.",
                "I filed for claim reimbursement under Chief Minister's Comprehensive Health Insurance Scheme for heart surgery, but hospital refused cashless treatment. Please clarify.",
                "Sanitation in the government district hospital is pathetic. Wards are filled with garbage and toilets are leaking. It is spreading infections rather than curing.",
                "There is a severe outbreak of dengue in our locality. We need regular fogging, medical camps, and blood testing kits at the local clinic."
            ],
            "scheme": "Chief Minister's Comprehensive Health Insurance Scheme",
            "docs": "Medical Certificate, Discharge Summary, Insurance Card, Aadhaar"
        },
        {
            "dept": "School Education Department (SCHOOL)",
            "texts": [
                "Midday meals provided in the government middle school in Salem are of very poor quality. Insects were found in rice. Kids fell sick. Please inspect the kitchen.",
                "We don't have toilets for girls in our government high school. Many female students are skipping school during cycles. Requesting immediate sanitation build.",
                "There is a severe shortage of teachers in our school. Only 3 teachers are handling 150 students across classes 1 to 8. Science and Math classes are neglected.",
                "Free bicycles under government welfare scheme have not been distributed to class 11 students in our block yet, though academic year is ending."
            ],
            "scheme": "Samagra Shiksha Abhiyan",
            "docs": "Student ID Card, Study Certificate, Parent Aadhaar"
        }
    ]

    towns = ["chennai", "coimbatore", "madurai", "tiruchirappalli", "salem", "erode", "tirunelveli", "vellore", "thanjavur"]
    priorities = ["Critical", "High", "Medium", "Low"]

    # Generate 105 realistic historical complaints
    current_time = datetime.now()
    
    # We will insert them with different dates over the past 30 days to populate the monthly trends Plotly chart nicely.
    for i in range(105):
        temp = random.choice(templates)
        dept = temp["dept"]
        text_content = random.choice(temp["texts"])
        scheme = temp["scheme"]
        docs = temp["docs"]
        
        # Add random variations to make text unique
        town = random.choice(towns)
        text_content += f" This is reported from {town.capitalize()} district."
        
        # Create timestamps distributed over the past 30 days
        days_ago = random.randint(0, 30)
        hours_ago = random.randint(0, 23)
        upload_time = current_time - timedelta(days=days_ago, hours=hours_ago)
        
        petition_code = f"PE-{i+1:04d}"
        user = random.choice(users)[1] # Username
        filename = f"petition_{petition_code}.pdf"
        
        # Incharge
        incharge_name = department_incharge.get(dept, ("Officer", "000"))[0]
        
        # Random parameters
        priority = random.choice(priorities)
        progress = random.randint(1, 4)
        expected_days = round(random.uniform(2.5, 15.0), 1)
        sentiment_score = round(random.uniform(-0.9, 0.1), 2)
        urgency_score = round(random.uniform(0.1, 0.9), 2)
        
        # Suggested resolution text
        res_map = {
            "Critical": "Immediate site inspection ordered. Emergency task force deployed to resolve within 48 hours.",
            "High": "Sent to executive engineer for immediate technical estimate. Funds will be allocated from block grant.",
            "Medium": "Assigned to field staff for inspection and scheduled maintenance inside the regular rotation.",
            "Low": "Logged in system. Department review scheduled in monthly coordination meeting."
        }
        suggested_resolution = res_map[priority] + f" Work will be supervised by {incharge_name}."

        cursor.execute("""
            INSERT INTO complaints (
                petition_code, user_id, filename, text_content, department, upload_time, 
                incharge, priority, progress, expected_days, duplicate_of, 
                suggested_resolution, gov_scheme, required_docs, sentiment_score, urgency_score, town
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            petition_code, user, filename, text_content, dept, upload_time.strftime("%Y-%m-%d %H:%M:%S"),
            incharge_name, priority, progress, expected_days, None, 
            suggested_resolution, scheme, docs, sentiment_score, urgency_score, town
        ))

    # Seed 10 Government schemes / FAQ circulars for RAG
    circulars = [
        ("Crop Compensation Rules for Natural Calamity", "Agriculture and Farmers Welfare Department (AGRI)", 
         "Under G.O. Ms. No. 124, farmers are eligible for crop compensation if damage exceeds 33%. For paddy crops, the compensation is Rs 20,000 per hectare. For groundnut, it is Rs 18,000 per hectare. Complainants must submit Chitta Land records, crop damage photos, and bank passbooks verified by the local VAO within 15 days of the calamity. Claims are settled directly through DBT (Direct Benefit Transfer) under the State Disaster Response Fund.",
         "Scheme Rules"),
        ("Drinking Water Supply Pipeline Maintenance Guidelines", "Municipal Administration and Water Supply Department (MAWS)", 
         "All urban local bodies must repair pipe leakages within 48 hours of citizen reporting. In case of sewage contamination, supply must be halted, and water tankers must be deployed free of charge to the affected area immediately. The estimated cost for minor pipe repairs up to Rs 50,000 is directly approved by the Ward Commissioner, and major works require Commissioner approval.",
         "Circular"),
        ("Rural Road Repair and Pothole Filling Timeframe", "Highways and Minor Ports Department (HWY)", 
         "Highway circular 882 states that potholes on state highways must be filled within 5 days of logging in the portal. District roads must be patched within 10 days. The Assistant Executive Engineer is personally responsible for supervising and signing off on repair quality. Citizens can report road quality issues online or by uploading photographs.",
         "Circular"),
        ("Electricity Meter Replacement & Billing Dispute Resolution", "Energy Department (ENERGY)", 
         "Electricity consumers claiming incorrect billings or fast meters can request meter testing by paying Rs 200. If the meter is found faulty (>2% error), the past 3 months' bills will be recalculated based on average usage, and the testing fee will be refunded. A new digital smart meter must be installed within 7 working days of testing report confirmation.",
         "Circular"),
        ("Free Housing Scheme for Tribal & Backward Classes", "Housing and Urban Development Department (HUD)", 
         "The HUD housing scheme provides free 1BHK concrete homes to eligible tribal families under Pradhan Mantri Awas Yojana (PMAY-G). Eligibility criteria: family must not own concrete house, annual income must be below Rs 1.5 Lakhs, and must hold community certificate. Application must be submitted to Block Development Officer (BDO) with Aadhaar, Income certificate, and land patta documents.",
         "Scheme Rules"),
        ("Higher Education Scholarship for Minorities and BC/MBC", "BC MBC and Minorities Welfare Department (BCMBC)", 
         "G.O. 45 offers 100% tuition fee waiver for BC/MBC students pursuing professional courses (Engineering, Medicine) whose family income is below Rs 2.5 Lakhs. Applications must be uploaded on the State Scholarship Portal before November 30. Direct benefit transfer is executed within 45 days of institutional validation.",
         "Scheme Rules"),
        ("Chief Minister Health Insurance Cashless Treatment Rules", "Health and Family Welfare Department (HEALTH)", 
         "Under CMCHIS, network hospitals are legally mandated to offer cashless treatment for 1,450 procedures. Denying treatment for pre-approved packages is a punishable offense under state medical rules. Complainants can lodge grievance. The district health officer will verify and issue warning to the hospital within 24 hours to secure immediate admission.",
         "Scheme Rules"),
        ("Midday Meal Food Safety and Hygiene Guidelines", "School Education Department (SCHOOL)", 
         "School midday meal kitchens must strictly follow FSSAI safety norms. Raw rice and lentils must be checked weekly. Prepared meals must be tasted by the school headmaster and parent committee member before serving to students. Any violation or sub-standard food distribution must be reported to the Chief Educational Officer (CEO) immediately, leading to license suspension within 3 days.",
         "Rules"),
        ("Irrigation Dam Water Release and Canal Desilting Schedule", "Water Resources Department (WRD)", 
         "Irrigation canals must be desilted annually during April-May prior to opening reservoirs. Water release for Kuruvai/Samba crops must be announced 15 days in advance based on storage levels. In case of canal blockages reported by farmers, local junior engineers must inspect and clear debris within 72 hours to prevent crop drying.",
         "Rules"),
        ("Disability Welfare Aid and Equipment Distribution Policy", "Welfare of Differently Abled Persons (DIFFABLE)", 
         "Differently abled individuals with >40% disability are eligible for free retrofitted motor vehicles, smart canes, and hearing aids. Applications must be submitted to the District Welfare Officer (DDWO) with a medical certificate, national ID card, and income certificate. Delivery is scheduled in quarterly welfare camps.",
         "Rules")
    ]

    for title, dept, content, cat in circulars:
        cursor.execute("""
            INSERT INTO circulars (title, department, content, category)
            VALUES (?, ?, ?, ?)
        """, (title, dept, content, cat))

    conn.commit()
    print("Database successfully seeded with 105 complaints and 10 circulars!")

if __name__ == "__main__":
    init_db()
