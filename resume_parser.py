import os
import re
import json
import PyPDF2
import docx
import spacy
from datetime import datetime
from dateutil import parser as date_parser
from typing import Dict, List, Optional, Union

class ResumeParser:
    def __init__(self):
        # Load English language model
        try:
            self.nlp = spacy.load("en_core_web_sm")
        except OSError:
            raise Exception("Please install the spaCy model by running: python -m spacy download en_core_web_sm")
        
        # Initialize patterns for different sections
        self.section_patterns = {
            'contact': r'(?i)(?:contact(?:\s*info(?:rmation)?)?|details|personal(?:\s*info(?:rmation)?)?)',
            'education': r'(?i)educat(?:ion|ional background)',
            'experience': r'(?i)(?:work|experience|employment|professional)(?:\s*(?:history|background|experience))?',
            'skills': r'(?i)(?:technical\s*)?skills?|competencies',
            'projects': r'(?i)projects?|personal\s*projects?',
            'certifications': r'(?i)certifications?|licenses?|certificates?',
            'languages': r'(?i)languages?|language\s*skills?',
        }
    
    def extract_text_from_pdf(self, file_path: str) -> str:
        """Extract text from PDF file."""
        with open(file_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
        return text
    
    def extract_text_from_docx(self, file_path: str) -> str:
        """Extract text from DOCX file."""
        doc = docx.Document(file_path)
        return "\n".join([paragraph.text for paragraph in doc.paragraphs])
    
    def extract_contact_info(self, text: str) -> Dict[str, str]:
        """Extract contact information from text."""
        contact_info = {}
        
        # Email
        email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
        if email_match:
            contact_info['email'] = email_match.group(0)
        
        # Phone numbers
        phone_matches = re.findall(r'(?:\+?\d{1,3}[-.\s]?)?(?:\(\d{3}\)|\d{3})[-.\s]?\d{3}[-.\s]?\d{4}', text)
        if phone_matches:
            contact_info['phone'] = phone_matches[0]
        
        # LinkedIn and other social media
        linkedin_match = re.search(r'linkedin\.com/in/[\w-]+', text.lower())
        if linkedin_match:
            contact_info['linkedin'] = f"https://{linkedin_match.group(0)}"
        
        return contact_info
    
    def extract_education(self, text: str) -> List[Dict]:
        """Extract education information."""
        education = []
        doc = self.nlp(text)
        
        # This is a simple implementation - you might want to enhance it
        # based on your specific needs and resume formats
        edu_patterns = [
            r'(?i)(?:b\.?s\.?|b\.?a\.?|b\.?e\.?|b\.?tech|bachelor|master|ph\.?d|doctorate).*?(?:\d{4}[-–]\d{4}|\d{4})',
            r'(?i)(?:master|msc|mba|m\.?a\.?|m\.?s\.?).*?(?:\d{4}[-–]\d{4}|\d{4})',
            r'(?i)(?:ph\.?d|doctorate).*?(?:\d{4}[-–]\d{4}|\d{4})'
        ]
        
        for pattern in edu_patterns:
            for match in re.finditer(pattern, text):
                education.append({
                    'degree': match.group(0).strip(),
                    'institution': 'N/A',  # This would need more sophisticated parsing
                    'year': re.search(r'\d{4}', match.group(0)).group(0)
                })
        
        return education
    
    def extract_skills(self, text: str) -> List[str]:
        """Extract skills from text."""
        # Common technical skills to look for
        common_skills = [
            'Python', 'Java', 'JavaScript', 'C++', 'C#', 'SQL', 'HTML', 'CSS',
            'React', 'Angular', 'Vue', 'Node.js', 'Django', 'Flask', 'Machine Learning',
            'Data Analysis', 'AWS', 'Docker', 'Kubernetes', 'Git', 'Linux', 'Agile',
            'Scrum', 'Project Management', 'Data Science', 'Big Data', 'AI', 'DevOps'
        ]
        
        found_skills = []
        for skill in common_skills:
            if re.search(r'\b' + re.escape(skill.lower()) + r'\b', text.lower()):
                found_skills.append(skill)
        
        return found_skills
    
    def extract_experience(self, text: str) -> List[Dict]:
        """Extract work experience information."""
        # This is a simplified implementation
        # A more robust solution would use NLP to parse dates and company names
        experience = []
        
        # Look for date patterns that might indicate job positions
        date_pattern = r'(?i)(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s*\d{4}|\d{1,2}/\d{4}'
        
        # Split text into lines and process each line
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        
        current_job = {}
        for i, line in enumerate(lines):
            # Look for job title pattern
            title_match = re.search(r'(?i)(?:senior\s+|junior\s+|assistant\s+)?(?:software\s+engineer|developer|data\s+scientist|designer|analyst)', line.lower())
            if title_match and 'title' not in current_job:
                current_job['title'] = title_match.group(0).title()
            
            # Look for company name (simplified)
            if ' at ' in line.lower() and 'title' in current_job and 'company' not in current_job:
                company = line.split(' at ')[-1].strip()
                current_job['company'] = company
            
            # Look for date range
            date_match = re.search(f'({date_pattern})\s*[-–]\s*({date_pattern}|present|current)', line.lower())
            if date_match and 'start_date' not in current_job:
                current_job['start_date'] = date_match.group(1)
                current_job['end_date'] = date_match.group(2)
                
                # If we have enough information, add the job to experience
                if 'title' in current_job and 'company' in current_job:
                    experience.append(current_job)
                    current_job = {}
        
        return experience
    
    def parse_resume(self, file_path: str) -> Dict:
        """Main method to parse a resume file."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # Extract text based on file type
        if file_path.lower().endswith('.pdf'):
            text = self.extract_text_from_pdf(file_path)
        elif file_path.lower().endswith(('.docx', '.doc')):
            text = self.extract_text_from_docx(file_path)
        else:
            raise ValueError("Unsupported file format. Please provide a PDF or DOCX file.")
        
        # Extract information
        result = {
            'contact_info': self.extract_contact_info(text),
            'education': self.extract_education(text),
            'skills': self.extract_skills(text),
            'experience': self.extract_experience(text),
            'raw_text': text[:1000] + '...' if len(text) > 1000 else text  # Include first 1000 chars of raw text
        }
        
        return result

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Parse resume and extract structured information.')
    parser.add_argument('resume_path', type=str, help='Path to the resume file (PDF or DOCX)')
    parser.add_argument('--output', '-o', type=str, help='Output JSON file (optional)')
    
    args = parser.parse_args()
    
    try:
        resume_parser = ResumeParser()
        result = resume_parser.parse_resume(args.resume_path)
        
        # Print results
        print("\n=== Resume Parser Results ===")
        print("\nContact Information:")
        for key, value in result['contact_info'].items():
            print(f"- {key.title()}: {value}")
        
        print("\nEducation:")
        for edu in result['education']:
            print(f"- {edu['degree']} ({edu['year']})")
        
        print("\nSkills:")
        print(", ".join(result['skills']))
        
        print("\nWork Experience:")
        for exp in result['experience']:
            print(f"- {exp.get('title', 'N/A')} at {exp.get('company', 'N/A')} "
                  f"({exp.get('start_date', 'N/A')} - {exp.get('end_date', 'N/A')})")
        
        # Save to file if output path is provided
        if args.output:
            with open(args.output, 'w') as f:
                json.dump(result, f, indent=2)
            print(f"\nResults saved to {args.output}")
    
    except Exception as e:
        print(f"Error: {str(e)}")
        return 1
    
    return 0

if __name__ == "__main__":
    import sys
    sys.exit(main())
