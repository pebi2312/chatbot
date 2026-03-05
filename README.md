# UriosPath AI - FSUU Guidance Chatbot

**Official Father Saturnino Urios University Digital Concierge**

## Overview
UriosPath AI is a specialized chatbot designed to reduce the administrative load on FSUU Guidance Office staff by providing accurate, real-time admission information to prospective students.

## Features
- **Identity**: Acts as "UriosPath AI," addressing users as "Future Urian"
- **Tone**: Professional yet accessible, institutional but welcoming
- **Core Knowledge**:
  - Complete enrollment process
  - Requirements and fees
  - Strand-based course recommendations
  - Location information

## Quick Start

### Prerequisites
- Python 3.10+
- Google Generative AI API Key (set as environment variable `GOOGLE_API_KEY`)
- Google OAuth Client ID/Secret (set `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`)
- Flask `SECRET_KEY` environment variable for session security

### Installation
```bash
pip install -r requirements.txt
```

### Running the App
```bash
python uriospath_ai.py
```

Visit `http://localhost:5000` in your browser.  Use the **Login with Google** link to authenticate;
subsequent queries will be saved under your account and you can view them via the **History** link.

### API Usage
**Endpoint**: `POST /chat` (requires authenticated session cookie)

**Request**:
```json
{
  "message": "What is the enrollment process?"
}
```

**Response**:
```json
{
  "response": "Welcome, Future Urian! The enrollment process at FSUU consists of 9 steps..."
}
```

### Testing the API
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello"}'
```

## Example Interactions

**User**: "hi"
**Response**: "Welcome, Future Urian! I'm UriosPath AI, your official Father Saturnino Urios University Digital Concierge. How can I assist you with your admission journey today?"

**User**: "what are the requirements"
**Response**: "To enroll at FSUU, you'll need the following requirements: Form 138 (Grade 12 Card), PSA Birth Certificate, Good Moral Certificate, 2x2 Photo (White background, name tag). The Entrance Exam Fee is usually 300 PHP. Would you like to know the next step in the Urian Trail?"

**User**: "I'm from STEM strand"
**Response**: "For STEM Students: Strongly recommend Nursing (CON), Civil/Industrial Engineering (CEIT), Computer Science or IT (CEIT), or BS Biology (CAS). Would you like to know the next step in the Urian Trail?"

## Knowledge Base

### Enrollment Trail (9 Steps)
1. Profiling (EIRC, College Building 2nd Floor). Graduates from Pueblos/Morelos skip this.
2. Admission Exam (Guidance Office, Ground Floor, in front of Chapel).
3. Enlistment/Approval (Program Deans).
4. Registrar (Submission & Scanning of Documents, Ground Floor).
5. Cashier (Initial Payment, Ground Floor).
6. DAO (Printing of Study Load).
7. Clinic (Medical Record Updates).
8. Printshop (School ID Photo & Uniform Sizing).
9. Admission Office (Submission of fully signed enrollment trail).

### Admission Exam & Fees
- Entrance Exam Fee: 300 PHP (2026 price)
- Requirements: Form 138 (Grade 12 Card), PSA Birth Certificate, Good Moral Certificate, 2x2 Photo (White background, name tag)

### Strand-to-Course Alignment
- **STEM**: Nursing (CON), Civil/Industrial Engineering (CEIT), Computer Science or IT (CEIT), BS Biology (CAS)
- **ABM**: Accountancy or Business Administration
- **HUMSS**: Criminology, PolSci, Psychology, or Teacher Education

### Contact Info
- Email: grant@urios.edu.ph
- Phone: (085) 975-9840 local 2212/2213
- Location: Ground Floor, CB Building, Main Campus, Butuan City.

## Constraints & Behavior
- Accuracy First: Directs to FSUU Cashier/Admission Office for unconfirmed fees
- Goal Alignment: Concise responses for efficiency
- User Guidance: Always asks about next step in Urian Trail after answering

## Technical Details
- **Language**: Python 3.10+
- **Backend Framework**: Flask
- **AI Framework**: Google GenAI (Gemini 1.5 Flash)
- **Architecture**: RESTful API with JSON exchange
- **System Prompt**: Integrated into Gemini model for consistent responses

## Deployment
Ready for immediate deployment in:
- FSUU Guidance Office kiosks
- Website integration
- Mobile app backend
- Social media messaging platforms

## Support
For technical issues or knowledge base updates, contact the FSUU IT Department.
