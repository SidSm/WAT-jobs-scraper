import json
import re
from typing import List, Dict, Any

class JobAvailabilityChecker:
    def __init__(self, jobs_data):
        """Initialize with job data (list of dictionaries or JSON string)"""
        if isinstance(jobs_data, str):
            self.jobs = json.loads(jobs_data)
        else:
            self.jobs = jobs_data
            
        # Define job criteria - easy to modify structure
        self.job_criteria = {
            "montana_baker": {
                "location_keywords": ["Montana", "MT"],
                "title_keywords": ["baker", "baking"],
                "description": "Baker positions in Montana"
            },
            "montana_server": {
                "location_keywords": ["Montana", "MT"],
                "title_keywords": ["server", "Server"],
                "description": "Server positions in Montana"
            },
            "idaho_hospitality": {
                "location_keywords": ["Idaho", "ID"],
                "title_keywords": ["hospitality", "Hospitality"],
                "description": "Hospitality crew positions in Idaho"
            }
        }
        
        # Define status patterns that indicate position is NOT available
        self.unavailable_status_patterns = [
            r"POSITION FULL.*2025",
            r"POSITION FULL$",
            r"CLOSED.*2025",
            r"NOT AVAILABLE",
            r"FILLED"
        ]
        
        # Define status patterns that indicate position IS available
        self.available_status_patterns = [
            r"BACK",
            r"LIFEGUARD",
            r"WILL BE OPEN SOON",
            r"VISA SPONSOR JOB",
            r"OPEN"
        ]
    
    def is_position_available(self, status: str) -> bool:
        """Check if a position is available based on status"""
        if not status:
            return True  # Assume available if no status
            
        status_upper = status.upper()
        
        # Check if status indicates unavailable
        for pattern in self.unavailable_status_patterns:
            if re.search(pattern, status_upper):
                return False
        
        # Check if status indicates available
        for pattern in self.available_status_patterns:
            if re.search(pattern, status_upper):
                return True
        
        # If status doesn't match any pattern, assume available
        return True
    
    def matches_criteria(self, job: Dict[str, Any], criteria: Dict[str, Any]) -> bool:
        """Check if a job matches the given criteria"""
        # Check location
        location_match = False
        job_location = job.get('location', '').upper()
        for location_keyword in criteria['location_keywords']:
            if location_keyword.upper() in job_location:
                location_match = True
                break
        
        if not location_match:
            return False
        
        # Check title/job type
        title_match = False
        job_title = job.get('title', '').lower()
        for title_keyword in criteria['title_keywords']:
            if title_keyword.lower() in job_title:
                title_match = True
                break
        
        return title_match
    
    def check_job_availability(self, job_type: str) -> List[Dict[str, Any]]:
        """Check availability for a specific job type"""
        if job_type not in self.job_criteria:
            print(f"Job type '{job_type}' not found in criteria")
            return []
        
        criteria = self.job_criteria[job_type]
        matching_jobs = []
        
        for job in self.jobs:
            if self.matches_criteria(job, criteria):
                is_available = self.is_position_available(job.get('status', ''))
                
                job_info = {
                    'title': job.get('title', 'N/A'),
                    'company': job.get('company', 'N/A'),
                    'location': job.get('location', 'N/A'),
                    'price': job.get('price', 'N/A'),
                    'status': job.get('status', 'N/A'),
                    'url': job.get('url', 'N/A'),
                    'available': is_available,
                    'expectations': job.get('expectations', [])
                }
                matching_jobs.append(job_info)
        
        return matching_jobs
    
    def check_all_jobs(self) -> Dict[str, List[Dict[str, Any]]]:
        """Check availability for all defined job types"""
        results = {}
        
        for job_type in self.job_criteria:
            results[job_type] = self.check_job_availability(job_type)
        
        return results
    
    def add_job_criteria(self, job_key: str, location_keywords: List[str], 
                        title_keywords: List[str], description: str = ""):
        """Add new job criteria to check"""
        self.job_criteria[job_key] = {
            "location_keywords": location_keywords,
            "title_keywords": title_keywords,
            "description": description or f"Jobs matching {title_keywords} in {location_keywords}"
        }
    
    def print_results(self, results: Dict[str, List[Dict[str, Any]]]):
        """Print formatted results"""
        print("🔍 JOB AVAILABILITY CHECKER RESULTS")
        print("=" * 50)
        
        for job_type, jobs in results.items():
            criteria = self.job_criteria[job_type]
            print(f"\n📋 {criteria['description'].upper()}")
            print("-" * 30)
            
            if not jobs:
                print("❌ No matching jobs found")
                continue
            
            available_jobs = [job for job in jobs if job['available']]
            unavailable_jobs = [job for job in jobs if not job['available']]
            
            print(f"Total found: {len(jobs)} | Available: {len(available_jobs)} | Full: {len(unavailable_jobs)}")
            
            if available_jobs:
                print("\n✅ AVAILABLE POSITIONS:")
                for i, job in enumerate(available_jobs, 1):
                    print(f"\n{i}. {job['title']} - {job['company']}")
                    print(f"   📍 Location: {job['location']}")
                    print(f"   💰 Price: {job['price']}")
                    print(f"   📊 Status: {job['status']}")
                    print(f"   🔗 URL: {job['url']}")
                    if job['expectations']:
                        print(f"   📝 Notes: {'; '.join(job['expectations'])}")
            
            if unavailable_jobs:
                print(f"\n❌ FULL/UNAVAILABLE POSITIONS ({len(unavailable_jobs)}):")
                for job in unavailable_jobs:
                    print(f"   • {job['title']} - {job['company']} ({job['status']})")
    
    def get_available_summary(self) -> Dict[str, int]:
        """Get a quick summary of available positions"""
        results = self.check_all_jobs()
        summary = {}
        
        for job_type, jobs in results.items():
            available_count = len([job for job in jobs if job['available']])
            total_count = len(jobs)
            summary[job_type] = {
                'available': available_count,
                'total': total_count,
                'description': self.job_criteria[job_type]['description']
            }
        
        return summary

# Usage example with your data
def main():
    # Your job data (paste the JSON data here)
    jobs_json = '''[
  {
    "url": "https://workandtravel.czech-us.cz/job-offer/signature-pool-management-czech-us/",
    "title": "Pool lifeguard",
    "location": "Virginia (VA)",
    "price": "$15.5 - $16 + BONUSES",
    "company": "Signature Pool Management",
    "status": "LIFEGUARD",
    "expectations": [
      "This employer pays your fees",
      "depending on your start date!"
    ]
  },
  {
    "url": "https://workandtravel.czech-us.cz/job-offer/polebridge-mercantile-bakery/",
    "title": "Baker + 1 more",
    "location": "Montana (MT)",
    "price": "$13/hour + TIPS",
    "company": "Polebridge Mercantile & Bakery",
    "status": "POSITION FULL FOR 2025",
    "expectations": [
      "Start date:late May - late Jun",
      "End date:early Sep - mid Sep"
    ]
  }
]'''
    
    # Initialize checker
    checker = JobAvailabilityChecker(jobs_json)
    
    # Add custom job criteria (example: Pool lifeguard in Virginia)
    checker.add_job_criteria(
        "virginia_lifeguard", 
        ["Virginia", "VA"], 
        ["lifeguard", "pool"], 
        "Pool lifeguard positions in Virginia"
    )
    
    # Check all jobs
    results = checker.check_all_jobs()
    
    # Print detailed results
    checker.print_results(results)
    
    # Get quick summary
    print("\n" + "="*50)
    print("📊 QUICK SUMMARY")
    print("="*50)
    summary = checker.get_available_summary()
    for job_type, stats in summary.items():
        print(f"{stats['description']}: {stats['available']}/{stats['total']} available")

if __name__ == "__main__":
    main()