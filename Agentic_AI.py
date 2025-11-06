import streamlit as st
import time
import json
from datetime import datetime
from typing import Dict, List, Tuple
import re
import io

# For PDF processing
try:
    import PyPDF2
except ImportError:
    PyPDF2 = None

# For DOCX processing
try:
    import docx
except ImportError:
    docx = None

# Page configuration
st.set_page_config(
    page_title="AI Career Mentor",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        text-align: center;
        padding: 20px;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        color: white;
        border-radius: 10px;
        margin-bottom: 20px;
    }
    .agent-card {
        padding: 20px;
        border-radius: 10px;
        border: 2px solid #e0e0e0;
        margin: 10px 0;
        transition: all 0.3s;
    }
    .agent-card:hover {
        border-color: #667eea;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    .working {
        animation: pulse 2s infinite;
        background: linear-gradient(90deg, #fff3e0 0%, #ffe0b2 100%);
    }
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.7; }
    }
    .skill-badge {
        display: inline-block;
        padding: 5px 15px;
        margin: 5px;
        background-color: #e3f2fd;
        border-radius: 20px;
        font-size: 14px;
    }
    .job-card {
        padding: 15px;
        border-left: 4px solid #4CAF50;
        background-color: #f5f5f5;
        margin: 10px 0;
        border-radius: 5px;
    }
    .course-card {
        padding: 15px;
        border-left: 4px solid #FF9800;
        background-color: #fff3e0;
        margin: 10px 0;
        border-radius: 5px;
    }
    .metric-card {
        text-align: center;
        padding: 15px;
        background: white;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .stProgress > div > div > div > div {
        background-color: #667eea;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'agents' not in st.session_state:
    st.session_state.agents = {
        'resume': {'name': '📄 Resume Analyzer', 'status': 'idle', 'color': '#2196F3'},
        'job_finder': {'name': '🔍 Job Finder', 'status': 'idle', 'color': '#4CAF50'},
        'skill_gap': {'name': '📊 Skill Gap Analyzer', 'status': 'idle', 'color': '#FF9800'},
        'learning': {'name': '📚 Learning Advisor', 'status': 'idle', 'color': '#9C27B0'},
        'interview': {'name': '🎤 Interview Coach', 'status': 'idle', 'color': '#F44336'}
    }

if 'user_data' not in st.session_state:
    st.session_state.user_data = {
        'name': '',
        'resume_text': '',
        'skills': [],
        'experience_years': 0,
        'education': '',
        'target_role': '',
        'resume_score': 0,
        'analysis_complete': False
    }

if 'job_results' not in st.session_state:
    st.session_state.job_results = []

if 'skill_gaps' not in st.session_state:
    st.session_state.skill_gaps = []

if 'recommended_courses' not in st.session_state:
    st.session_state.recommended_courses = []

if 'interview_questions' not in st.session_state:
    st.session_state.interview_questions = []

if 'current_question_idx' not in st.session_state:
    st.session_state.current_question_idx = 0

if 'interview_responses' not in st.session_state:
    st.session_state.interview_responses = []

# Helper Functions
def extract_text_from_pdf(file) -> str:
    """Extract text from PDF file"""
    if PyPDF2 is None:
        return None
    
    try:
        pdf_reader = PyPDF2.PdfReader(file)
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text()
        return text
    except Exception as e:
        st.error(f"Error reading PDF: {e}")
        return None

def extract_text_from_docx(file) -> str:
    """Extract text from DOCX file"""
    if docx is None:
        return None
    
    try:
        doc = docx.Document(file)
        text = ""
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
        return text
    except Exception as e:
        st.error(f"Error reading DOCX: {e}")
        return None

def extract_text_from_txt(file) -> str:
    """Extract text from TXT file"""
    try:
        return file.read().decode('utf-8')
    except Exception as e:
        st.error(f"Error reading TXT: {e}")
        return None

def process_uploaded_resume(uploaded_file) -> str:
    """Process uploaded resume file and extract text"""
    if uploaded_file is None:
        return None
    
    file_type = uploaded_file.name.split('.')[-1].lower()
    
    if file_type == 'pdf':
        if PyPDF2 is None:
            st.error("PyPDF2 not installed. Install with: pip install PyPDF2")
            return None
        return extract_text_from_pdf(uploaded_file)
    
    elif file_type == 'docx':
        if docx is None:
            st.error("python-docx not installed. Install with: pip install python-docx")
            return None
        return extract_text_from_docx(uploaded_file)
    
    elif file_type == 'txt':
        return extract_text_from_txt(uploaded_file)
    
    else:
        st.error("Unsupported file format. Please upload PDF, DOCX, or TXT file.")
        return None

def update_agent_status(agent_id: str, status: str):
    """Update agent status"""
    st.session_state.agents[agent_id]['status'] = status

def simulate_agent_work(agent_id: str, duration: float = 1.5):
    """Simulate agent processing with progress bar"""
    update_agent_status(agent_id, 'working')
    progress_bar = st.progress(0)
    for i in range(100):
        time.sleep(duration / 100)
        progress_bar.progress(i + 1)
    update_agent_status(agent_id, 'complete')
    progress_bar.empty()

# Resume Analyzer Agent
def analyze_resume(resume_text: str, target_role: str) -> Dict:
    """Resume Analyzer Agent: Analyzes resume and extracts key information"""
    
    # Extract skills (simple keyword extraction)
    common_skills = [
        'Python', 'Java', 'JavaScript', 'React', 'Node.js', 'SQL', 'MongoDB',
        'Machine Learning', 'Data Analysis', 'AWS', 'Docker', 'Kubernetes',
        'Leadership', 'Communication', 'Project Management', 'Agile', 'Scrum',
        'HTML', 'CSS', 'Git', 'REST API', 'Microservices', 'CI/CD',
        'TensorFlow', 'PyTorch', 'Pandas', 'NumPy', 'Excel', 'Tableau',
        'Azure', 'GCP', 'Linux', 'Bash', 'Jenkins', 'Ansible'
    ]
    
    found_skills = []
    resume_lower = resume_text.lower()
    for skill in common_skills:
        if skill.lower() in resume_lower:
            found_skills.append(skill)
    
    # Calculate resume score based on various factors
    score = 0
    score += min(len(found_skills) * 5, 40)  # Skills (max 40 points)
    score += min(len(resume_text) / 50, 20)  # Content length (max 20 points)
    
    if any(word in resume_lower for word in ['managed', 'led', 'developed', 'implemented']):
        score += 15  # Action words
    if any(word in resume_lower for word in ['achieved', 'increased', 'reduced', 'improved']):
        score += 15  # Quantifiable achievements
    if '@' in resume_text:
        score += 5  # Contact info
    if any(word in resume_lower for word in ['bachelor', 'master', 'phd', 'degree']):
        score += 5  # Education
    
    score = min(score, 100)
    
    # Extract experience years
    exp_pattern = r'(\d+)\+?\s*(?:years?|yrs?)\s*(?:of)?\s*(?:experience)?'
    exp_match = re.search(exp_pattern, resume_lower)
    experience_years = int(exp_match.group(1)) if exp_match else 0
    
    return {
        'skills': found_skills,
        'score': score,
        'experience_years': experience_years,
        'feedback': generate_resume_feedback(score, found_skills)
    }

def generate_resume_feedback(score: int, skills: List[str]) -> List[str]:
    """Generate feedback based on resume analysis"""
    feedback = []
    
    if score >= 80:
        feedback.append("✅ Excellent resume! Well-structured with strong content.")
    elif score >= 60:
        feedback.append("✓ Good resume, but there's room for improvement.")
    else:
        feedback.append("⚠️ Resume needs significant improvement.")
    
    if len(skills) < 5:
        feedback.append("• Add more technical skills relevant to your target role")
    if score < 70:
        feedback.append("• Include quantifiable achievements (e.g., 'Increased efficiency by 30%')")
        feedback.append("• Use strong action verbs (Led, Developed, Implemented, Achieved)")
    
    feedback.append("• Ensure contact information is clearly visible")
    feedback.append("• Tailor your resume for each job application")
    
    return feedback

# Job Finder Agent
def find_jobs(skills: List[str], target_role: str, experience: int) -> List[Dict]:
    """Job Finder Agent: Simulates job search across multiple platforms"""
    
    # Simulated job listings
    job_templates = [
        {
            'platform': 'LinkedIn',
            'companies': ['Google', 'Microsoft', 'Amazon', 'Meta', 'Apple'],
            'titles_templates': [f'Senior {target_role}', f'{target_role} II', f'Lead {target_role}']
        },
        {
            'platform': 'Naukri',
            'companies': ['Infosys', 'TCS', 'Wipro', 'Tech Mahindra', 'HCL'],
            'titles_templates': [f'{target_role}', f'Senior {target_role}', f'{target_role} Specialist']
        },
        {
            'platform': 'Indeed',
            'companies': ['IBM', 'Oracle', 'Salesforce', 'Adobe', 'SAP'],
            'titles_templates': [f'{target_role} Engineer', f'{target_role} Developer', f'Senior {target_role}']
        }
    ]
    
    jobs = []
    for template in job_templates:
        for i, company in enumerate(template['companies']):
            title = template['titles_templates'][i % len(template['titles_templates'])]
            
            # Match percentage based on skills
            match_percentage = min(60 + len(skills) * 3, 95)
            
            jobs.append({
                'title': title,
                'company': company,
                'platform': template['platform'],
                'location': ['Remote', 'Bangalore', 'Mumbai', 'Hyderabad', 'Pune'][i % 5],
                'experience_required': f"{max(experience-1, 0)}-{experience+2} years",
                'match_percentage': match_percentage - (i * 2),
                'salary': f"₹{(experience + 5) * 100000}-{(experience + 8) * 100000}",
                'posted': ['2 days ago', '1 week ago', '3 days ago', 'Today', '5 days ago'][i % 5]
            })
    
    # Sort by match percentage
    jobs.sort(key=lambda x: x['match_percentage'], reverse=True)
    return jobs[:10]  # Return top 10

# Skill Gap Agent
def analyze_skill_gaps(user_skills: List[str], target_role: str) -> List[Dict]:
    """Skill Gap Agent: Identifies missing skills based on market trends"""
    
    # Role-based required skills
    role_skills = {
        'Software Engineer': ['Python', 'Java', 'Git', 'SQL', 'REST API', 'Docker', 'Kubernetes', 'CI/CD'],
        'Data Scientist': ['Python', 'Machine Learning', 'SQL', 'Statistics', 'Pandas', 'NumPy', 'TensorFlow', 'Tableau'],
        'Frontend Developer': ['JavaScript', 'React', 'HTML', 'CSS', 'Git', 'TypeScript', 'Redux', 'Webpack'],
        'Backend Developer': ['Python', 'Node.js', 'SQL', 'MongoDB', 'REST API', 'Microservices', 'Docker', 'AWS'],
        'Full Stack Developer': ['JavaScript', 'React', 'Node.js', 'SQL', 'MongoDB', 'Git', 'Docker', 'AWS'],
        'DevOps Engineer': ['Docker', 'Kubernetes', 'AWS', 'CI/CD', 'Jenkins', 'Ansible', 'Linux', 'Bash'],
        'Product Manager': ['Agile', 'Scrum', 'Project Management', 'Communication', 'Leadership', 'SQL', 'Excel'],
        'Data Analyst': ['SQL', 'Excel', 'Python', 'Tableau', 'Data Analysis', 'Statistics', 'Communication']
    }
    
    # Get required skills for the role (with fuzzy matching)
    required_skills = []
    for role, skills in role_skills.items():
        if role.lower() in target_role.lower():
            required_skills = skills
            break
    
    if not required_skills:
        required_skills = role_skills.get('Software Engineer', [])
    
    # Find missing skills
    user_skills_lower = [s.lower() for s in user_skills]
    gaps = []
    
    for skill in required_skills:
        if skill.lower() not in user_skills_lower:
            gaps.append({
                'skill': skill,
                'importance': 'High' if skill in required_skills[:4] else 'Medium',
                'market_demand': f"{85 + (hash(skill) % 15)}%"
            })
    
    return gaps

# Learning Agent
def recommend_courses(skill_gaps: List[Dict], user_skills: List[str]) -> List[Dict]:
    """Learning Agent: Recommends courses to fill skill gaps"""
    
    course_database = {
        'Python': [
            {'name': 'Complete Python Bootcamp', 'platform': 'Udemy', 'duration': '40 hours', 'rating': 4.6, 'price': '₹499'},
            {'name': 'Python for Everybody', 'platform': 'Coursera', 'duration': '8 weeks', 'rating': 4.8, 'price': 'Free'}
        ],
        'Machine Learning': [
            {'name': 'Machine Learning Specialization', 'platform': 'Coursera', 'duration': '3 months', 'rating': 4.9, 'price': '₹3,999/month'},
            {'name': 'Machine Learning A-Z', 'platform': 'Udemy', 'duration': '44 hours', 'rating': 4.5, 'price': '₹499'}
        ],
        'Docker': [
            {'name': 'Docker Mastery', 'platform': 'Udemy', 'duration': '19 hours', 'rating': 4.6, 'price': '₹499'},
            {'name': 'Docker for Beginners', 'platform': 'YouTube', 'duration': '4 hours', 'rating': 4.7, 'price': 'Free'}
        ],
        'React': [
            {'name': 'React - The Complete Guide', 'platform': 'Udemy', 'duration': '48 hours', 'rating': 4.6, 'price': '₹499'},
            {'name': 'React Specialization', 'platform': 'Coursera', 'duration': '4 months', 'rating': 4.7, 'price': '₹3,999/month'}
        ],
        'AWS': [
            {'name': 'AWS Certified Solutions Architect', 'platform': 'Udemy', 'duration': '24 hours', 'rating': 4.7, 'price': '₹499'},
            {'name': 'AWS Training', 'platform': 'AWS', 'duration': 'Self-paced', 'rating': 4.8, 'price': 'Free'}
        ],
        'SQL': [
            {'name': 'The Complete SQL Bootcamp', 'platform': 'Udemy', 'duration': '9 hours', 'rating': 4.6, 'price': '₹499'},
            {'name': 'SQL for Data Science', 'platform': 'Coursera', 'duration': '4 weeks', 'rating': 4.6, 'price': 'Free'}
        ],
        'JavaScript': [
            {'name': 'JavaScript: The Complete Guide', 'platform': 'Udemy', 'duration': '52 hours', 'rating': 4.6, 'price': '₹499'},
            {'name': 'JavaScript Algorithms', 'platform': 'freeCodeCamp', 'duration': '300 hours', 'rating': 4.8, 'price': 'Free'}
        ]
    }
    
    recommendations = []
    for gap in skill_gaps[:5]:  # Top 5 skill gaps
        skill = gap['skill']
        if skill in course_database:
            for course in course_database[skill][:2]:  # Top 2 courses per skill
                course_info = course.copy()
                course_info['skill'] = skill
                course_info['priority'] = gap['importance']
                recommendations.append(course_info)
        else:
            # Generic recommendation
            recommendations.append({
                'name': f'Learn {skill}',
                'platform': 'Google Search',
                'duration': 'Varies',
                'rating': 4.5,
                'price': 'Free-Paid',
                'skill': skill,
                'priority': gap['importance']
            })
    
    return recommendations

# Interview Agent
def generate_interview_questions(target_role: str, skills: List[str]) -> List[Dict]:
    """Interview Agent: Generates role-specific interview questions"""
    
    questions_database = {
        'technical': [
            "Explain the difference between supervised and unsupervised learning.",
            "What is the difference between a list and a tuple in Python?",
            "Explain how REST APIs work and their key principles.",
            "What is the purpose of Docker and how does it differ from virtual machines?",
            "Describe the SOLID principles in software development.",
            "What is the difference between SQL and NoSQL databases?",
            "Explain the concept of Big O notation and its importance.",
            "What are microservices and their advantages over monolithic architecture?"
        ],
        'behavioral': [
            "Tell me about a time when you faced a challenging project. How did you handle it?",
            "Describe a situation where you had to work with a difficult team member.",
            "How do you prioritize tasks when you have multiple deadlines?",
            "Tell me about a time you failed and what you learned from it.",
            "How do you stay updated with the latest technology trends?",
            "Describe your ideal work environment and team structure.",
            "How do you handle constructive criticism?"
        ],
        'situational': [
            "How would you approach debugging a critical production issue?",
            "If you disagreed with your manager's technical decision, what would you do?",
            "How would you explain a complex technical concept to a non-technical stakeholder?",
            "What would you do if you missed a project deadline?",
            "How would you handle a situation where requirements keep changing?"
        ]
    }
    
    questions = []
    
    # Add technical questions
    for q in questions_database['technical'][:4]:
        questions.append({'type': 'Technical', 'question': q})
    
    # Add behavioral questions
    for q in questions_database['behavioral'][:3]:
        questions.append({'type': 'Behavioral', 'question': q})
    
    # Add situational questions
    for q in questions_database['situational'][:2]:
        questions.append({'type': 'Situational', 'question': q})
    
    return questions

def evaluate_interview_response(question_type: str, response: str) -> Dict:
    """Evaluate interview response and provide feedback"""
    
    response_lower = response.lower()
    word_count = len(response.split())
    
    score = 0
    feedback = []
    
    # Length evaluation
    if word_count < 20:
        feedback.append("❌ Response too brief. Aim for more detailed answers (50-150 words).")
        score += 20
    elif word_count > 200:
        feedback.append("⚠️ Response quite lengthy. Try to be more concise while covering key points.")
        score += 70
    else:
        feedback.append("✅ Good response length!")
        score += 90
    
    # Content evaluation based on type
    if question_type == 'Technical':
        if any(word in response_lower for word in ['example', 'instance', 'such as', 'like']):
            feedback.append("✅ Good use of examples!")
            score += 10
        if any(word in response_lower for word in ['because', 'therefore', 'thus', 'since']):
            feedback.append("✅ Clear reasoning demonstrated!")
            score += 10
    
    elif question_type == 'Behavioral':
        if any(word in response_lower for word in ['situation', 'task', 'action', 'result']):
            feedback.append("✅ Good STAR method structure!")
            score += 15
        if any(word in response_lower for word in ['learned', 'improved', 'developed']):
            feedback.append("✅ Shows growth mindset!")
            score += 10
    
    elif question_type == 'Situational':
        if any(word in response_lower for word in ['would', 'first', 'then', 'finally']):
            feedback.append("✅ Clear step-by-step approach!")
            score += 15
    
    # General positive indicators
    if any(word in response_lower for word in ['collaborate', 'team', 'communicate']):
        feedback.append("✅ Demonstrates teamwork!")
        score += 5
    
    score = min(score, 100)
    
    if score >= 80:
        overall = "Excellent response! 🌟"
    elif score >= 60:
        overall = "Good response with room for improvement. 👍"
    else:
        overall = "Needs improvement. Consider elaborating more. 💪"
    
    return {
        'score': score,
        'overall': overall,
        'feedback': feedback
    }

# Main UI
st.markdown('<div class="main-header"><h1>🎯 AI-Powered Job & Career Mentor</h1><p>Your Personal Career Coach with 5 Specialized AI Agents</p></div>', unsafe_allow_html=True)

# Sidebar - Agent Status
with st.sidebar:
    st.header("🤖 AI Agent Status")
    st.markdown("---")
    
    for agent_id, agent_info in st.session_state.agents.items():
        status_emoji = {
            'idle': '⚪',
            'working': '🟡',
            'complete': '🟢'
        }.get(agent_info['status'], '⚪')
        
        st.markdown(f"""
        **{agent_info['name']}**  
        {status_emoji} {agent_info['status'].upper()}
        """)
        st.markdown("---")
    
    st.header("📊 Career Progress")
    if st.session_state.user_data['analysis_complete']:
        st.metric("Resume Score", f"{st.session_state.user_data['resume_score']}/100")
        st.metric("Skills Found", len(st.session_state.user_data['skills']))
        st.metric("Skill Gaps", len(st.session_state.skill_gaps))
        st.metric("Jobs Found", len(st.session_state.job_results))

# Main Tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📄 Resume Analysis",
    "🔍 Job Search",
    "📊 Skill Gap Analysis",
    "📚 Learning Path",
    "🎤 Interview Prep"
])

# TAB 1: Resume Analysis
with tab1:
    st.header("📄 Resume Analyzer Agent")
    st.markdown("Upload your resume and get AI-powered insights!")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        name = st.text_input("Full Name", placeholder="John Doe")
        target_role = st.text_input("Target Role", placeholder="Software Engineer")
        
        # File upload option
        st.markdown("### 📎 Upload Your Resume")
        uploaded_file = st.file_uploader(
            "Choose a file (PDF, DOCX, or TXT)",
            type=['pdf', 'docx', 'txt'],
            help="Upload your resume in PDF, DOCX, or TXT format"
        )
        
        resume_text = ""
        
        if uploaded_file is not None:
            with st.spinner("Processing your resume..."):
                resume_text = process_uploaded_resume(uploaded_file)
                
                if resume_text:
                    st.success(f"✅ Resume uploaded successfully! ({len(resume_text)} characters)")
                    
                    # Show preview in expander
                    with st.expander("📄 Preview Resume Content"):
                        st.text_area("Resume Text", resume_text, height=200, disabled=True)
        
        st.markdown("### ⌨️ Or Paste Resume Text")
        manual_resume = st.text_area(
            "Paste Your Resume Content (if not uploading file)",
            height=200,
            placeholder="Paste your complete resume text here including skills, experience, education, and achievements...",
            value=resume_text if resume_text else ""
        )
        
        # Use manual text if no file uploaded
        if not resume_text and manual_resume:
            resume_text = manual_resume
        
        if st.button("🚀 Analyze Resume", type="primary", use_container_width=True):
            if resume_text and target_role:
                with st.spinner("Resume Analyzer Agent is processing..."):
                    simulate_agent_work('resume', 2)
                    
                    analysis = analyze_resume(resume_text, target_role)
                    
                    st.session_state.user_data.update({
                        'name': name,
                        'resume_text': resume_text,
                        'target_role': target_role,
                        'skills': analysis['skills'],
                        'experience_years': analysis['experience_years'],
                        'resume_score': analysis['score'],
                        'analysis_complete': True
                    })
                    
                    st.success("✅ Resume analysis complete!")
                    st.rerun()
            else:
                st.error("Please provide your resume (upload file or paste text) and target role!")
    
    with col2:
        if st.session_state.user_data['analysis_complete']:
            st.markdown("### 📊 Resume Score")
            score = st.session_state.user_data['resume_score']
            
            st.markdown(f"""
            <div class="metric-card">
                <h1 style="color: {'#4CAF50' if score >= 80 else '#FF9800' if score >= 60 else '#F44336'};">
                    {score}/100
                </h1>
                <p>{'Excellent' if score >= 80 else 'Good' if score >= 60 else 'Needs Work'}</p>
            </div>
            """, unsafe_allow_html=True)
            
            st.progress(score / 100)
    
    # Display analysis results
    if st.session_state.user_data['analysis_complete']:
        st.markdown("---")
        st.subheader("🎯 Analysis Results")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Skills Found", len(st.session_state.user_data['skills']))
        with col2:
            st.metric("Experience", f"{st.session_state.user_data['experience_years']} years")
        with col3:
            st.metric("Target Role", st.session_state.user_data['target_role'])
        
        st.markdown("### 💡 Your Skills")
        skills_html = "".join([f'<span class="skill-badge">{skill}</span>' for skill in st.session_state.user_data['skills']])
        st.markdown(skills_html, unsafe_allow_html=True)
        
        st.markdown("### 📋 Recommendations")
        analysis = analyze_resume(st.session_state.user_data['resume_text'], st.session_state.user_data['target_role'])
        for feedback in analysis['feedback']:
            st.markdown(feedback)

# TAB 2: Job Search
with tab2:
    st.header("🔍 Job Finder Agent")
    st.markdown("Searching across LinkedIn, Naukri, and Indeed for the best opportunities!")
    
    if not st.session_state.user_data['analysis_complete']:
        st.warning("⚠️ Please complete resume analysis first!")
    else:
        if st.button("🔍 Search Jobs", type="primary", use_container_width=True):
            with st.spinner("Job Finder Agent is searching across multiple platforms..."):
                simulate_agent_work('job_finder', 2.5)
                
                jobs = find_jobs(
                    st.session_state.user_data['skills'],
                    st.session_state.user_data['target_role'],
                    st.session_state.user_data['experience_years']
                )
                
                st.session_state.job_results = jobs
                st.success(f"✅ Found {len(jobs)} matching jobs!")
                st.rerun()
        
        if st.session_state.job_results:
            st.markdown(f"### 💼 Top Job Matches ({len(st.session_state.job_results)} found)")
            
            # Filter options
            col1, col2, col3 = st.columns(3)
            with col1:
                platform_filter = st.selectbox("Platform", ["All"] + list(set([j['platform'] for j in st.session_state.job_results])))
            with col2:
                location_filter = st.selectbox("Location", ["All"] + list(set([j['location'] for j in st.session_state.job_results])))
            with col3:
                min_match = st.slider("Minimum Match %", 0, 100, 70)
            
            # Filter jobs
            filtered_jobs = st.session_state.job_results
            if platform_filter != "All":
                filtered_jobs = [j for j in filtered_jobs if j['platform'] == platform_filter]
            if location_filter != "All":
                filtered_jobs = [j for j in filtered_jobs if j['location'] == location_filter]
            filtered_jobs = [j for j in filtered_jobs if j['match_percentage'] >= min_match]
            
            # Display jobs
            for job in filtered_jobs:
                match_color = '#4CAF50' if job['match_percentage'] >= 85 else '#FF9800' if job['match_percentage'] >= 70 else '#F44336'
                st.markdown(f"""
                <div class="job-card">
                    <h3>{job['title']} at {job['company']}</h3>
                    <p><strong>Platform:</strong> {job['platform']} | <strong>Location:</strong> {job['location']} | <strong>Posted:</strong> {job['posted']}</p>
                    <p><strong>Experience Required:</strong> {job['experience_required']} | <strong>Salary:</strong> {job['salary']}</p>
                    <p style="color: {match_color}; font-weight: bold;">Match Score: {job['match_percentage']}%</p>
                </div>
                """, unsafe_allow_html=True)

# TAB 3: Skill Gap Analysis
with tab3:
    st.header("📊 Skill Gap Analyzer Agent")
    st.markdown("Identifying gaps between your skills and market demands!")
    
    if not st.session_state.user_data['analysis_complete']:
        st.warning("⚠️ Please complete resume analysis first!")
    else:
        if st.button("📊 Analyze Skill Gaps", type="primary", use_container_width=True):
            with st.spinner("Skill Gap Agent is analyzing market trends..."):
                simulate_agent_work('skill_gap', 2)
                
                gaps = analyze_skill_gaps(
                    st.session_state.user_data['skills'],
                    st.session_state.user_data['target_role']
                )
                
                st.session_state.skill_gaps = gaps
                st.success(f"✅ Analysis complete! Found {len(gaps)} skill gaps!")
                st.rerun()
        
        if st.session_state.skill_gaps:
            st.markdown(f"### 🎯 Skill Gaps Identified ({len(st.session_state.skill_gaps)})")
            
            col1, col2 = st.columns([2, 1])
            
            with col1:
                st.markdown("#### Missing Skills for Your Target Role")
                for gap in st.session_state.skill_gaps:
                    importance_color = '#F44336' if gap['importance'] == 'High' else '#FF9800'
                    st.markdown(f"""
                    <div style="padding: 15px; border-left: 4px solid {importance_color}; background-color: #f5f5f5; margin: 10px 0; border-radius: 5px;">
                        <h4>{gap['skill']}</h4>
                        <p><strong>Importance:</strong> <span style="color: {importance_color};">{gap['importance']}</span> | <strong>Market Demand:</strong> {gap['market_demand']}</p>
                    </div>
                    """, unsafe_allow_html=True)
            
            with col2:
                st.markdown("#### 📈 Priority Breakdown")
                high_priority = len([g for g in st.session_state.skill_gaps if g['importance'] == 'High'])
                medium_priority = len([g for g in st.session_state.skill_gaps if g['importance'] == 'Medium'])
                
                st.metric("High Priority", high_priority)
                st.metric("Medium Priority", medium_priority)
                
                if high_priority > 0:
                    st.warning(f"⚠️ Focus on {high_priority} high-priority skills first!")
                else:
                    st.success("✅ No critical skill gaps!")
        else:
            st.info("Click the button above to analyze your skill gaps!")

# TAB 4: Learning Path
with tab4:
    st.header("📚 Learning Advisor Agent")
    st.markdown("Personalized course recommendations to bridge your skill gaps!")
    
    if not st.session_state.skill_gaps:
        st.warning("⚠️ Please complete skill gap analysis first!")
    else:
        if st.button("📚 Get Learning Recommendations", type="primary", use_container_width=True):
            with st.spinner("Learning Agent is curating personalized courses..."):
                simulate_agent_work('learning', 2)
                
                courses = recommend_courses(
                    st.session_state.skill_gaps,
                    st.session_state.user_data['skills']
                )
                
                st.session_state.recommended_courses = courses
                st.success(f"✅ Found {len(courses)} relevant courses!")
                st.rerun()
        
        if st.session_state.recommended_courses:
            st.markdown(f"### 🎓 Recommended Learning Path ({len(st.session_state.recommended_courses)} courses)")
            
            # Filter options
            col1, col2 = st.columns(2)
            with col1:
                platform_filter = st.selectbox("Platform", 
                    ["All"] + list(set([c['platform'] for c in st.session_state.recommended_courses])),
                    key="course_platform")
            with col2:
                priority_filter = st.selectbox("Priority", ["All", "High", "Medium"], key="course_priority")
            
            # Filter courses
            filtered_courses = st.session_state.recommended_courses
            if platform_filter != "All":
                filtered_courses = [c for c in filtered_courses if c['platform'] == platform_filter]
            if priority_filter != "All":
                filtered_courses = [c for c in filtered_courses if c['priority'] == priority_filter]
            
            # Display courses
            for i, course in enumerate(filtered_courses):
                priority_color = '#F44336' if course['priority'] == 'High' else '#FF9800'
                
                with st.expander(f"📘 {course['name']} - {course['skill']}", expanded=(i<3)):
                    col1, col2 = st.columns([3, 1])
                    
                    with col1:
                        st.markdown(f"""
                        <div class="course-card">
                            <p><strong>Platform:</strong> {course['platform']}</p>
                            <p><strong>Duration:</strong> {course['duration']}</p>
                            <p><strong>Rating:</strong> {'⭐' * int(course['rating'])} {course['rating']}/5</p>
                            <p><strong>Price:</strong> {course['price']}</p>
                            <p><strong>Priority:</strong> <span style="color: {priority_color}; font-weight: bold;">{course['priority']}</span></p>
                        </div>
                        """, unsafe_allow_html=True)
                    
                    with col2:
                        if st.button(f"🔗 Enroll", key=f"enroll_{i}"):
                            st.success("Opening course page...")
            
            # Learning roadmap
            st.markdown("---")
            st.subheader("🗺️ Suggested Learning Roadmap")
            
            high_priority_courses = [c for c in st.session_state.recommended_courses if c['priority'] == 'High']
            medium_priority_courses = [c for c in st.session_state.recommended_courses if c['priority'] == 'Medium']
            
            if high_priority_courses:
                st.markdown("**Phase 1: High Priority Skills (0-3 months)**")
                for course in high_priority_courses[:3]:
                    st.markdown(f"- {course['name']} ({course['skill']})")
            
            if medium_priority_courses:
                st.markdown("**Phase 2: Medium Priority Skills (3-6 months)**")
                for course in medium_priority_courses[:3]:
                    st.markdown(f"- {course['name']} ({course['skill']})")

# TAB 5: Interview Prep
with tab5:
    st.header("🎤 Interview Coach Agent")
    st.markdown("Practice with AI-generated questions and get instant feedback!")
    
    if not st.session_state.user_data['analysis_complete']:
        st.warning("⚠️ Please complete resume analysis first!")
    else:
        col1, col2 = st.columns([3, 1])
        
        with col1:
            if not st.session_state.interview_questions:
                if st.button("🎤 Start Mock Interview", type="primary", use_container_width=True):
                    with st.spinner("Interview Agent is preparing questions..."):
                        simulate_agent_work('interview', 2)
                        
                        questions = generate_interview_questions(
                            st.session_state.user_data['target_role'],
                            st.session_state.user_data['skills']
                        )
                        
                        st.session_state.interview_questions = questions
                        st.session_state.current_question_idx = 0
                        st.session_state.interview_responses = []
                        st.success(f"✅ Prepared {len(questions)} interview questions!")
                        st.rerun()
            else:
                # Interview in progress
                if st.session_state.current_question_idx < len(st.session_state.interview_questions):
                    current_q = st.session_state.interview_questions[st.session_state.current_question_idx]
                    
                    st.markdown(f"### Question {st.session_state.current_question_idx + 1} of {len(st.session_state.interview_questions)}")
                    st.markdown(f"**Type:** {current_q['type']}")
                    
                    st.info(f"❓ {current_q['question']}")
                    
                    response = st.text_area(
                        "Your Answer:",
                        height=200,
                        placeholder="Type your answer here... Aim for 50-150 words.",
                        key=f"response_{st.session_state.current_question_idx}"
                    )
                    
                    col_a, col_b, col_c = st.columns([1, 1, 2])
                    
                    with col_a:
                        if st.button("⏭️ Skip", use_container_width=True):
                            st.session_state.current_question_idx += 1
                            st.rerun()
                    
                    with col_b:
                        if st.button("✅ Submit Answer", type="primary", use_container_width=True):
                            if response:
                                with st.spinner("Evaluating your response..."):
                                    evaluation = evaluate_interview_response(current_q['type'], response)
                                    
                                    st.session_state.interview_responses.append({
                                        'question': current_q['question'],
                                        'type': current_q['type'],
                                        'response': response,
                                        'evaluation': evaluation
                                    })
                                    
                                    st.session_state.current_question_idx += 1
                                    st.rerun()
                            else:
                                st.error("Please provide an answer!")
                    
                    # Show progress
                    progress = (st.session_state.current_question_idx) / len(st.session_state.interview_questions)
                    st.progress(progress)
                    
                else:
                    # Interview complete
                    st.success("🎉 Interview Complete! Here's your performance summary:")
                    
                    if st.session_state.interview_responses:
                        # Calculate overall score
                        total_score = sum([r['evaluation']['score'] for r in st.session_state.interview_responses])
                        avg_score = total_score / len(st.session_state.interview_responses)
                        
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("Questions Answered", len(st.session_state.interview_responses))
                        with col2:
                            st.metric("Average Score", f"{avg_score:.0f}/100")
                        with col3:
                            performance = "Excellent" if avg_score >= 80 else "Good" if avg_score >= 60 else "Needs Practice"
                            st.metric("Performance", performance)
                        
                        st.markdown("---")
                        st.subheader("📊 Detailed Feedback")
                        
                        for i, resp in enumerate(st.session_state.interview_responses):
                            with st.expander(f"Question {i+1}: {resp['type']}", expanded=(i<2)):
                                st.markdown(f"**Q:** {resp['question']}")
                                st.markdown(f"**Your Answer:** {resp['response']}")
                                st.markdown(f"**Score:** {resp['evaluation']['score']}/100")
                                st.markdown(f"**{resp['evaluation']['overall']}**")
                                st.markdown("**Feedback:**")
                                for feedback in resp['evaluation']['feedback']:
                                    st.markdown(feedback)
                        
                        if st.button("🔄 Start New Interview", use_container_width=True):
                            st.session_state.interview_questions = []
                            st.session_state.current_question_idx = 0
                            st.session_state.interview_responses = []
                            st.rerun()
        
        with col2:
            if st.session_state.interview_questions:
                st.markdown("### 📝 Interview Progress")
                
                answered = len(st.session_state.interview_responses)
                total = len(st.session_state.interview_questions)
                
                st.metric("Completed", f"{answered}/{total}")
                
                if st.session_state.interview_responses:
                    avg_score = sum([r['evaluation']['score'] for r in st.session_state.interview_responses]) / len(st.session_state.interview_responses)
                    st.metric("Avg Score", f"{avg_score:.0f}/100")
                
                st.markdown("### 💡 Interview Tips")
                st.markdown("""
                - **STAR Method**: Situation, Task, Action, Result
                - **Be specific**: Use concrete examples
                - **Show impact**: Quantify achievements
                - **Be concise**: 1-2 minutes per answer
                - **Ask questions**: Show interest
                """)

# Footer
st.markdown("---")
st.markdown("""
<div style="text-align: center; padding: 20px; color: #666;">
    <p>🤖 Powered by 5 Specialized AI Agents | Built with Streamlit</p>
    <p>💡 <strong>Pro Tip:</strong> Complete all steps in order for the best career guidance experience!</p>
</div>
""", unsafe_allow_html=True)