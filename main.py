#!/usr/bin/env python3
"""
AI Hospitality Sentiment Dashboard Server (Vercel Version)
Serves the HTML dashboard and provides API endpoints for data
"""

import csv
import os
from datetime import datetime
from flask import Flask, render_template_string, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# Global variables
reviews_data = []
last_updated = None

def load_real_data():
    """Load real data from CSV file - copied from working version"""
    global reviews_data, last_updated
    
    reviews = []
    
    # Use data.csv file for Vercel deployment
    csv_files = ['data.csv']
    
    for csv_file in csv_files:
        print(f"DEBUG: Attempting to load file: {csv_file}")
        print(f"DEBUG: File exists: {os.path.exists(csv_file)}")
        if os.path.exists(csv_file):
            try:
                # Try different encodings to handle various file formats
                encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
                file_loaded = False
                
                for encoding in encodings:
                    try:
                        # Clear reviews list for each encoding attempt to prevent duplicates
                        temp_reviews = []
                        
                        with open(csv_file, 'r', encoding=encoding) as file:
                            reader = csv.DictReader(file)
                            file_reviews = 0
                            
                            # Get column names for processing
                            columns = reader.fieldnames
                            
                            for row in reader:
                                # Handle different column structures
                                hotel_name = row.get('hotel_name', '') or row.get('Hotel Name', '') or row.get('hotel', '')
                                review_date = row.get('review_date', '') or row.get('Review Date', '') or row.get('date', '1/1/2024')
                                bubble = row.get('bubble', '') or row.get('Bubble', '') or row.get('rating', '3')
                                content = row.get('content', '') or row.get('Content', '') or row.get('review', '')
                                title = row.get('title', '') or row.get('Title', '') or row.get('summary', '')
                                
                                # Parse bubble rating safely
                                try:
                                    bubble_rating = int(float(bubble)) if bubble else 3
                                except (ValueError, TypeError):
                                    bubble_rating = 3
                                
                                # Determine city from hotel name if not provided
                                hotel_city = row.get('hotel_city', '') or row.get('Hotel City', '') or row.get('city', '')
                                if not hotel_city:
                                    if 'Osaka' in hotel_name:
                                        hotel_city = 'Osaka'
                                    elif 'Tokyo' in hotel_name:
                                        hotel_city = 'Tokyo'
                                    elif 'Shanghai' in hotel_name:
                                        hotel_city = 'Shanghai'
                                    elif 'Chengdu' in hotel_name:
                                        hotel_city = 'Chengdu'
                                    else:
                                        hotel_city = 'Unknown'
                                
                                # Get keywords from CSV or extract from content
                                raw_keywords = row.get('keywords', '') or row.get('Keywords', '')
                                if raw_keywords:
                                    # Use keywords from CSV
                                    keywords = raw_keywords
                                else:
                                    # Extract keywords from content
                                    keywords = extract_keywords(content)
                                
                                # Create review object
                                review = {
                                    'hotel_name': hotel_name,
                                    'hotel_city': hotel_city,
                                    'review_date': review_date,
                                    'bubble': bubble_rating,
                                    'content': content,
                                    'title': title,
                                    'categories': row.get('categories', 'room_quality') or row.get('Categories', 'room_quality'),
                                    'sentiment_scores': row.get('sentiment_scores', '{"room_quality": "positive" if bubble_rating > 3 else "negative"}'),
                                    'performance_scores': row.get('performance_scores', '{"room_quality": bubble_rating}'),
                                    'business_summary': row.get('business_summary', f"Review rating: {bubble_rating}/5. {'Positive' if bubble_rating > 3 else 'Negative'} overall experience."),
                                    'keywords': keywords
                                }
                                temp_reviews.append(review)
                                file_reviews += 1
                            
                            # Only add to main reviews list if we successfully loaded with this encoding
                            reviews.extend(temp_reviews)
                            print(f"Loaded {file_reviews} reviews from {csv_file} using {encoding} encoding")
                            file_loaded = True
                            break  # Successfully loaded with this encoding
                            
                    except UnicodeDecodeError:
                        continue  # Try next encoding
                    except Exception as e:
                        print(f"Error processing {csv_file} with {encoding} encoding: {e}")
                        continue
                
                if not file_loaded:
                    print(f"Failed to load {csv_file} with any encoding")
                    
            except Exception as e:
                print(f"Error loading {csv_file}: {e}")
        else:
            print(f"File not found: {csv_file}")
    
    print(f"Total reviews loaded: {len(reviews)}")
    
    # Quick duplicate check (simplified for performance)
    unique_count = len(set(review['content'][:50] for review in reviews))
    print(f"Unique reviews: {unique_count}")
    
    reviews_data = reviews
    last_updated = datetime.now()
    return reviews

def extract_keywords(text):
    """Extract simple keywords from review text, filtering out common words"""
    if not text:
        return ""
    
    # Simple keyword extraction - split by common delimiters and filter
    words = text.replace(',', ' ').replace('.', ' ').replace('!', ' ').replace('?', ' ').split()
    
    # Basic stop words list - much shorter and more focused
    stop_words = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by',
        'is', 'was', 'are', 'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does', 'did',
        'will', 'would', 'could', 'should', 'may', 'might', 'can', 'this', 'that', 'these', 'those',
        'i', 'you', 'he', 'she', 'it', 'we', 'they', 'me', 'him', 'her', 'us', 'them',
        'my', 'your', 'his', 'her', 'its', 'our', 'their', 'very', 'from', 'just', 'only',
        'also', 'too', 'so', 'as', 'if', 'then', 'else', 'when', 'where', 'why', 'how',
        'what', 'which', 'who', 'whom', 'whose', 'all', 'any', 'both', 'each', 'few',
        'more', 'most', 'other', 'some', 'such', 'no', 'nor', 'not', 'here', 'there',
        'hotel', 'room', 'stay', 'good', 'great', 'nice', 'excellent', 'amazing', 'wonderful',
        'fantastic', 'perfect', 'love', 'like', 'bad', 'terrible', 'awful', 'horrible', 'worst',
        'hate', 'disappointed', 'poor', 'worst', 'okay', 'ok', 'fine', 'decent', 'average',
        'several', 'many', 'few', 'some', 'none', 'every', 'either', 'neither', 'two', 'three',
        'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'hundred', 'thousand', 'million',
        'billion', 'time', 'times', 'day', 'days', 'night', 'nights', 'morning', 'afternoon',
        'evening', 'week', 'weeks', 'month', 'months', 'year', 'years', 'today', 'yesterday',
        'tomorrow', 'now', 'then', 'ago', 'before', 'after', 'during', 'while', 'since', 'until',
        'by', 'from', 'to', 'of', 'in', 'on', 'at', 'for', 'with', 'without', 'against', 'toward', 'towards'
    }
    
    # Filter out stop words and short words, but be less aggressive
    keywords = [word.lower() for word in words if len(word) > 2 and word.lower() not in stop_words]
    
    # Count frequency
    keyword_count = {}
    for keyword in keywords:
        keyword_count[keyword] = keyword_count.get(keyword, 0) + 1
    
    # Return top keywords as string
    top_keywords = sorted(keyword_count.items(), key=lambda x: x[1], reverse=True)[:10]
    return '; '.join([f"{kw}:{count}" for kw, count in top_keywords])

def calculate_sentiment_metrics(data):
    """Calculate sentiment metrics from review data"""
    if not data:
        return {
            'total_reviews': 0,
            'positive_percent': 0,
            'negative_percent': 0,
            'avg_bubble': 0,
            'net_sentiment_score': 0
        }
    
    total_reviews = len(data)
    positive_reviews = sum(1 for r in data if r['bubble'] > 3)
    negative_reviews = sum(1 for r in data if r['bubble'] <= 3)
    
    positive_percent = round((positive_reviews / total_reviews) * 100) if total_reviews > 0 else 0
    negative_percent = round((negative_reviews / total_reviews) * 100) if total_reviews > 0 else 0
    
    avg_bubble = round(sum(r['bubble'] for r in data) / total_reviews, 1) if total_reviews > 0 else 0
    
    # Net sentiment: positive - negative percentage
    net_sentiment_score = positive_percent - negative_percent
    
    return {
        'total_reviews': total_reviews,
        'positive_percent': positive_percent,
        'negative_percent': negative_percent,
        'avg_bubble': avg_bubble,
        'net_sentiment_score': net_sentiment_score
    }

def get_top_keywords(data, limit=15):
    """Get top keywords from review data"""
    if not data:
        return []
    
    try:
        # Collect all keywords from reviews
        all_keywords = {}
        keywords_found = 0
        
        for review in data:
            keywords_text = review.get('keywords', '')
            if keywords_text:
                keywords_found += 1
                # Parse keywords in format "keyword:count; keyword2:count2"
                keyword_pairs = keywords_text.split(';')
                for pair in keyword_pairs:
                    if ':' in pair:
                        try:
                            keyword, count_str = pair.strip().split(':', 1)
                            keyword = keyword.strip()
                            count = int(count_str)
                            all_keywords[keyword] = all_keywords.get(keyword, 0) + count
                        except ValueError:
                            # If parsing fails, treat the whole pair as a single keyword
                            keyword = pair.strip()
                            if keyword:
                                all_keywords[keyword] = all_keywords.get(keyword, 0) + 1
                    else:
                        # If no colon, treat as a single keyword
                        keyword = pair.strip()
                        if keyword:
                            all_keywords[keyword] = all_keywords.get(keyword, 0) + 1
        
        # Reduced debug output for performance
        if all_keywords:
            # Sort by count and return top keywords
            sorted_keywords = sorted(all_keywords.items(), key=lambda x: x[1], reverse=True)
            top_keywords = sorted_keywords[:limit]
            return top_keywords
        else:
            print("No keywords found in any reviews")
            return []
            
    except Exception as e:
        print(f"Error processing keywords: {e}")
        return []

def get_category_sentiment_data(data):
    """Get sentiment data by category - copied from working version"""
    if not data:
        return {}
    
    try:
        # Define the 7 categories (removed overall_experience)
        categories = [
            'room_quality', 'service_staff', 'food_dining', 'location',
            'facilities', 'digital_experience', 'business_services'
        ]
        
        category_data = {cat: {'positive': 0, 'negative': 0, 'total': 0} for cat in categories}
        
        # Disable debug output for performance
        debug_count = 0
        max_debug_reviews = 0  # No debug output for faster processing
        
        for review in data:
            # Get the actual categories from the review data
            review_categories = review.get('categories', 'room_quality')
            
            # Handle multiple categories - split by common delimiters
            if isinstance(review_categories, str):
                # Split by common delimiters: comma, semicolon, pipe, or "and"
                category_list = []
                # First split by semicolon, then by comma, then by "and"
                raw_categories = []
                temp_categories = review_categories.split(';')
                for temp_cat in temp_categories:
                    if ',' in temp_cat:
                        raw_categories.extend(temp_cat.split(','))
                    else:
                        raw_categories.append(temp_cat)
                
                # Also handle "and" and "&" separators
                final_categories = []
                for raw_cat in raw_categories:
                    if ' and ' in raw_cat:
                        final_categories.extend(raw_cat.split(' and '))
                    elif ' & ' in raw_cat:
                        final_categories.extend(raw_cat.split(' & '))
                    else:
                        final_categories.append(raw_cat)
                
                for raw_cat in final_categories:
                    # Clean and standardize each category
                    clean_cat = raw_cat.lower().strip()
                    if clean_cat:  # Only process non-empty categories
                        # Map common variations to our standard categories
                        if any(keyword in clean_cat for keyword in ['room', 'quality', 'bed', 'sleep', 'comfort', 'cleanliness']):
                            category_list.append('room_quality')
                        elif any(keyword in clean_cat for keyword in ['business', 'corporate', 'meeting', 'conference', 'work', 'professional', 'office', 'executive', 'management', 'administrative']):
                            category_list.append('business_services')
                        elif any(keyword in clean_cat for keyword in ['service', 'staff', 'concierge', 'reception', 'hospitality', 'helpful', 'friendly']):
                            category_list.append('service_staff')
                        elif any(keyword in clean_cat for keyword in ['food', 'dining', 'restaurant', 'breakfast', 'meal', 'cuisine', 'bar']):
                            category_list.append('food_dining')
                        elif any(keyword in clean_cat for keyword in ['location', 'area', 'neighborhood', 'access', 'convenient', 'central', 'near']):
                            category_list.append('location')
                        elif any(keyword in clean_cat for keyword in ['facility', 'facilities', 'amenity', 'amenities', 'pool', 'gym', 'spa', 'fitness', 'wellness', 'equipment', 'infrastructure']):
                            category_list.append('facilities')
                        elif any(keyword in clean_cat for keyword in ['digital', 'online', 'app', 'wifi', 'internet', 'technology', 'booking', 'mobile', 'web', 'electronic']):
                            category_list.append('digital_experience')
                
                # If no specific categories were identified, default to room_quality
                if not category_list:
                    category_list = ['room_quality']
            else:
                category_list = ['room_quality']
            
            # Remove duplicates while preserving order
            unique_categories = []
            for cat in category_list:
                if cat not in unique_categories:
                    unique_categories.append(cat)
            
            # Count positive/negative reviews for each identified category
            for category in unique_categories:
                # Ensure the category exists in our data structure
                if category not in category_data:
                    category = 'room_quality'
                
                if review['bubble'] > 3:
                    category_data[category]['positive'] += 1
                else:
                    category_data[category]['negative'] += 1
                category_data[category]['total'] += 1
            
            debug_count += 1
        
        return category_data
    except Exception as e:
        print(f"Error processing category sentiment: {e}")
        return {}

def get_year_over_year_data(data):
    """Get year-over-year review data by hotel - copied from working version"""
    if not data:
        return {}
    
    try:
        year_data = {}
        
        for review in data:
            hotel_name = review['hotel_name']
            review_date = review['review_date']
            bubble = review['bubble']
            
            # Parse date (handle multiple formats)
            try:
                if '/' in review_date:
                    # Format: M/D/YYYY
                    date_parts = review_date.split('/')
                    if len(date_parts) >= 3:
                        year = date_parts[2]
                    else:
                        year = '2024'
                elif '-' in review_date:
                    # Format: YYYY-MM-DD
                    year = review_date.split('-')[0]
                else:
                    year = '2024'
            except:
                year = '2024'
            
            # Initialize hotel data structure
            if hotel_name not in year_data:
                year_data[hotel_name] = {}
            
            if year not in year_data[hotel_name]:
                year_data[hotel_name][year] = {
                    'total': 0,
                    'positive': 0,
                    'negative': 0,
                    'avg_bubble': []
                }
            
            # Update counts
            year_data[hotel_name][year]['total'] += 1
            year_data[hotel_name][year]['avg_bubble'].append(bubble)
            
            if bubble > 3:
                year_data[hotel_name][year]['positive'] += 1
            else:
                year_data[hotel_name][year]['negative'] += 1
        
        # Calculate averages for bubbles
        for hotel in year_data:
            for year in year_data[hotel]:
                bubbles = year_data[hotel][year]['avg_bubble']
                year_data[hotel][year]['avg_bubble'] = round(sum(bubbles) / len(bubbles), 1) if bubbles else 0
                total = year_data[hotel][year]['total']
                year_data[hotel][year]['positive_percent'] = round((year_data[hotel][year]['positive'] / total) * 100) if total > 0 else 0
        
        return year_data
    except Exception as e:
        print(f"Error processing year-over-year data: {e}")
        return {}

def filter_by_date(review_date, start_date, end_date):
    """Filter reviews by date range - copied from working version"""
    try:
        # Parse review date (handle multiple formats)
        if isinstance(review_date, str):
            if '/' in review_date:
                # Format: M/D/YYYY
                date_parts = review_date.split('/')
                if len(date_parts) >= 3:
                    review_dt = datetime(int(date_parts[2]), int(date_parts[0]), int(date_parts[1]))
                else:
                    return False
            elif '-' in review_date:
                # Format: YYYY-MM-DD
                review_dt = datetime.fromisoformat(review_date)
            else:
                return False
        else:
            return False
        
        # Apply start date filter
        if start_date:
            start_dt = datetime.fromisoformat(start_date)
            if review_dt < start_dt:
                return False
        
        # Apply end date filter
        if end_date:
            end_dt = datetime.fromisoformat(end_date)
            if review_dt > end_dt:
                return False
        
        return True
    except Exception as e:
        return False

def filter_trend_by_hotel_city(year_trend, hotel_filter, city_filter):
    """Filter trend data by hotel and city, or aggregate if no specific filters - copied from working version"""
    if not hotel_filter and not city_filter:
        # No specific filters - aggregate all hotels into one total trend line
        aggregated_trend = {}
        
        # Get all years from all hotels
        all_years = set()
        for hotel_data in year_trend.values():
            all_years.update(hotel_data.keys())
        
        # Aggregate data by year
        for year in sorted(all_years):
            total_reviews = 0
            total_positive = 0
            total_negative = 0
            all_bubbles = []
            
            for hotel_name, hotel_data in year_trend.items():
                if year in hotel_data:
                    year_data = hotel_data[year]
                    total_reviews += year_data['total']
                    total_positive += year_data['positive']
                    total_negative += year_data['negative']
                    all_bubbles.extend(year_data['avg_bubble'] if isinstance(year_data['avg_bubble'], list) else [year_data['avg_bubble']])
            
            if total_reviews > 0:
                avg_bubble = round(sum(all_bubbles) / len(all_bubbles), 1) if all_bubbles else 0
                positive_percent = round((total_positive / total_reviews) * 100) if total_reviews > 0 else 0
                
                aggregated_trend[year] = {
                    'total': total_reviews,
                    'positive': total_positive,
                    'negative': total_negative,
                    'avg_bubble': avg_bubble,
                    'positive_percent': positive_percent
                }
        
        return {'Total (All Hotels)': aggregated_trend}
    
    else:
        # Specific filters applied - filter the trend data
        filtered_trend = {}
        
        for hotel_name, hotel_data in year_trend.items():
            # Check if hotel matches filter
            if hotel_filter and hotel_name != hotel_filter:
                continue
            
            # For city filtering, we need to check if this hotel is in the specified city
            # This is simplified for Vercel - in a full implementation, we'd need city data
            if city_filter:
                # For now, we'll include all hotels when city filter is applied
                # In a full implementation, we'd filter by city
                pass
            
            filtered_trend[hotel_name] = hotel_data
        
        return filtered_trend

# Load data on startup
load_real_data()
print(f"Loaded {len(reviews_data)} reviews")

# Fallback sample data if loading fails
if not reviews_data:
    print("Using fallback sample data")
    reviews_data = [
        {"hotel_name": "Conrad Shanghai", "hotel_city": "Shanghai", "bubble": 5, "content": "Very pleasant stay at this hotel, with spacious and very clean rooms. Great location and very convenient for my business trip. Special thanks to the nice staff in the hotel.", "categories": "room_quality", "review_date": "2024-01-15", "title": "Excellent Business Stay", "keywords": "spacious:1; clean:1; location:1; staff:1", "business_summary": "Review rating: 5/5. Positive overall experience.", "sentiment_scores": '{"room_quality": "positive"}', "performance_scores": '{"room_quality": 5}'},
        {"hotel_name": "Conrad Shanghai", "hotel_city": "Shanghai", "bubble": 4, "content": "Great location, nice and large hotel rooms. Also very friendly staff. Rosemary in particular was very kind and helpful.", "categories": "service_staff", "review_date": "2024-01-20", "title": "Great Service", "keywords": "location:1; rooms:1; staff:1; friendly:1", "business_summary": "Review rating: 4/5. Positive overall experience.", "sentiment_scores": '{"service_staff": "positive"}', "performance_scores": '{"service_staff": 4}'},
        {"hotel_name": "Hilton Tokyo", "hotel_city": "Tokyo", "bubble": 2, "content": "The breakfast was disappointing. Limited options and poor quality food. Staff seemed overwhelmed.", "categories": "food_dining", "review_date": "2024-01-25", "title": "Poor Breakfast", "keywords": "breakfast:1; disappointing:1; limited:1; poor:1", "business_summary": "Review rating: 2/5. Negative overall experience.", "sentiment_scores": '{"food_dining": "negative"}', "performance_scores": '{"food_dining": 2}'},
        {"hotel_name": "Hilton Tokyo", "hotel_city": "Tokyo", "bubble": 5, "content": "Amazing facilities and very modern design. The gym and pool are excellent. Perfect for business travelers.", "categories": "facilities", "review_date": "2024-02-01", "title": "Modern Facilities", "keywords": "facilities:1; modern:1; gym:1; pool:1; business:1", "business_summary": "Review rating: 5/5. Positive overall experience.", "sentiment_scores": '{"facilities": "positive"}', "performance_scores": '{"facilities": 5}'},
        {"hotel_name": "Conrad Shanghai", "hotel_city": "Shanghai", "bubble": 1, "content": "Terrible wifi connection throughout the hotel. Very slow and constantly disconnecting. Made it impossible to work.", "categories": "digital_experience", "review_date": "2024-02-05", "title": "WiFi Issues", "keywords": "wifi:1; slow:1; disconnecting:1; work:1", "business_summary": "Review rating: 1/5. Negative overall experience.", "sentiment_scores": '{"digital_experience": "negative"}', "performance_scores": '{"digital_experience": 1}'},
        {"hotel_name": "Hilton Tokyo", "hotel_city": "Tokyo", "bubble": 4, "content": "Excellent business center with all necessary facilities. Very helpful staff for meeting arrangements.", "categories": "business_services", "review_date": "2024-02-10", "title": "Great Business Center", "keywords": "business:1; center:1; facilities:1; staff:1; meetings:1", "business_summary": "Review rating: 4/5. Positive overall experience.", "sentiment_scores": '{"business_services": "positive"}', "performance_scores": '{"business_services": 4}'},
        {"hotel_name": "Conrad Shanghai", "hotel_city": "Shanghai", "bubble": 5, "content": "Perfect location in the heart of the city. Easy access to shopping and restaurants. Very convenient for tourists.", "categories": "location", "review_date": "2024-02-15", "title": "Perfect Location", "keywords": "location:1; shopping:1; restaurants:1; convenient:1", "business_summary": "Review rating: 5/5. Positive overall experience.", "sentiment_scores": '{"location": "positive"}', "performance_scores": '{"location": 5}'},
        {"hotel_name": "Hilton Tokyo", "hotel_city": "Tokyo", "bubble": 2, "content": "Room service was very slow and food arrived cold. Not worth the high prices they charge.", "categories": "food_dining", "review_date": "2024-02-20", "title": "Poor Room Service", "keywords": "room:1; service:1; slow:1; cold:1; expensive:1", "business_summary": "Review rating: 2/5. Negative overall experience.", "sentiment_scores": '{"food_dining": "negative"}', "performance_scores": '{"food_dining": 2}'},
        {"hotel_name": "Conrad Shanghai", "hotel_city": "Shanghai", "bubble": 5, "content": "Beautiful hotel with stunning views of the city. The executive lounge is fantastic with great service.", "categories": "service_staff", "review_date": "2024-02-25", "title": "Stunning Views", "keywords": "beautiful:1; views:1; executive:1; lounge:1; service:1", "business_summary": "Review rating: 5/5. Positive overall experience.", "sentiment_scores": '{"service_staff": "positive"}', "performance_scores": '{"service_staff": 5}'},
        {"hotel_name": "Hilton Tokyo", "hotel_city": "Tokyo", "bubble": 3, "content": "The hotel is quite old and needs renovation. Rooms are outdated and facilities are not modern.", "categories": "facilities", "review_date": "2024-03-01", "title": "Needs Renovation", "keywords": "old:1; renovation:1; outdated:1; facilities:1", "business_summary": "Review rating: 3/5. Negative overall experience.", "sentiment_scores": '{"facilities": "negative"}', "performance_scores": '{"facilities": 3}'}
    ]

# Debug endpoint to check data loading
@app.route('/api/debug')
def debug():
    return jsonify({
        "total_reviews": len(reviews_data),
        "sample_review": reviews_data[0] if reviews_data else None,
        "data_type": "real_csv" if len(reviews_data) > 10 else "sample_data",
        "current_directory": os.getcwd(),
        "files_in_directory": os.listdir('.') if os.path.exists('.') else [],
        "data_csv_exists": os.path.exists('data.csv'),
        "data_csv_size": os.path.getsize('data.csv') if os.path.exists('data.csv') else 0,
        "load_data_output": "Check Vercel logs for load_data() output"
    })

@app.route('/')
def home():
    try:
        with open('dashboard.html', 'r', encoding='utf-8') as f:
            html_content = f.read()
        return html_content
    except Exception as e:
        return jsonify({
            "message": "AI Hospitality Sentiment Dashboard API",
            "status": "running",
            "total_reviews": len(reviews_data),
            "endpoints": ["/api/data", "/api/negative-reviews", "/api/health"],
            "error": f"Could not load dashboard: {str(e)}"
        })

@app.route('/dashboard')
def dashboard():
    try:
        with open('dashboard.html', 'r', encoding='utf-8') as f:
            html_content = f.read()
        return html_content
    except Exception as e:
        return f"<h1>Dashboard Error</h1><p>Could not load dashboard: {str(e)}</p>"

@app.route('/api/info')
def api_info():
    return jsonify({
        "message": "AI Hospitality Sentiment Dashboard API",
        "status": "running",
        "total_reviews": len(reviews_data),
        "endpoints": ["/api/data", "/api/negative-reviews", "/api/health", "/api/info"],
        "data_source": "Real CSV data" if len(reviews_data) > 10 else "Sample data"
    })

@app.route('/api/health')
def health():
    return jsonify({"status": "healthy", "reviews_loaded": len(reviews_data)})

@app.route('/api/data')
def get_data():
    """API endpoint to get dashboard data - copied from working version"""
    global reviews_data
    
    # Apply filters from query parameters
    filtered_data = reviews_data.copy()
    
    hotel_filter = request.args.get('hotel')
    city_filter = request.args.get('city')
    start_date_filter = request.args.get('startDate')
    end_date_filter = request.args.get('endDate')
    search_filter = request.args.get('search', '').lower()
    
    if hotel_filter:
        filtered_data = [r for r in filtered_data if r['hotel_name'] == hotel_filter]
    
    if city_filter:
        filtered_data = [r for r in filtered_data if r['hotel_city'] == city_filter]
    
    # Apply date filtering
    if start_date_filter or end_date_filter:
        filtered_data = [r for r in filtered_data if filter_by_date(r['review_date'], start_date_filter, end_date_filter)]
    
    if search_filter:
        filtered_data = [r for r in filtered_data if 
            search_filter in r['content'].lower() or
            search_filter in r['title'].lower() or
            search_filter in r['keywords'].lower()]
    
    # Calculate metrics from filtered data
    metrics = calculate_sentiment_metrics(filtered_data)
    
    # Get keywords from filtered data
    keywords = get_top_keywords(filtered_data)
    
    # Get category sentiment from filtered data
    category_sentiment = get_category_sentiment_data(filtered_data)
    
    # Get year trend - ALWAYS use ALL data (not filtered by date) for trend chart
    # This ensures the trend chart shows the full historical view regardless of date filters
    year_trend = get_year_over_year_data(reviews_data)
    
    # If specific hotel or city is selected, filter the trend data accordingly
    if hotel_filter or city_filter:
        year_trend = filter_trend_by_hotel_city(year_trend, hotel_filter, city_filter)
    else:
        year_trend = filter_trend_by_hotel_city(year_trend, None, None)
    
    # Get unique values for filters
    hotels = sorted(list(set(r['hotel_name'] for r in reviews_data)))
    cities = sorted(list(set(r['hotel_city'] for r in reviews_data)))
    
    # Prepare table data
    table_data = filtered_data[:20]  # Limit to 20 rows
    
    return jsonify({
        'metrics': metrics,
        'keywords': keywords,
        'category_sentiment': category_sentiment,
        'year_trend': year_trend,
        'table_data': table_data,
        'filters': {
            'hotels': hotels,
            'cities': cities
        },
        'last_updated': last_updated.isoformat() if last_updated else None
    })

@app.route('/api/keyword-search')
def search_by_keyword():
    """API endpoint to search reviews by keyword - copied from working version"""
    global reviews_data
    
    keyword = request.args.get('keyword', '').lower()
    if not keyword:
        return jsonify({'reviews': [], 'count': 0})
    
    # Apply current filters from query parameters
    filtered_data = reviews_data.copy()
    
    hotel_filter = request.args.get('hotel')
    city_filter = request.args.get('city')
    start_date_filter = request.args.get('startDate')
    end_date_filter = request.args.get('endDate')
    
    if hotel_filter:
        filtered_data = [r for r in filtered_data if r['hotel_name'] == hotel_filter]
    
    if city_filter:
        filtered_data = [r for r in filtered_data if r['hotel_city'] == city_filter]
    
    # Apply date filtering
    if start_date_filter or end_date_filter:
        filtered_data = [r for r in filtered_data if filter_by_date(r['review_date'], start_date_filter, end_date_filter)]
    
    # Search for keyword in the full filtered dataset
    matching_reviews = []
    for review in filtered_data:
        if (keyword in review.get('content', '').lower() or
            keyword in review.get('title', '').lower() or
            keyword in review.get('keywords', '').lower()):
            matching_reviews.append(review)
    
    # Limit results to prevent overwhelming the UI
    limited_reviews = matching_reviews[:50]
    
    return jsonify({
        'reviews': limited_reviews,
        'count': len(matching_reviews),
        'limited_count': len(limited_reviews)
    })

@app.route('/api/negative-reviews')
def get_negative_reviews_by_category():
    """API endpoint to get negative reviews grouped by category for improvement analysis"""
    global reviews_data
    
    hotel = request.args.get('hotel')
    city = request.args.get('city')
    start_date_filter = request.args.get('startDate')
    end_date_filter = request.args.get('endDate')
    
    # Apply current filters from query parameters
    filtered_data = reviews_data.copy()
    
    if hotel:
        filtered_data = [r for r in filtered_data if r.get('hotel_name', '') == hotel]
    
    if city:
        filtered_data = [r for r in filtered_data if r.get('hotel_city', '') == city]
    
    # Apply date filtering
    if start_date_filter or end_date_filter:
        filtered_data = [r for r in filtered_data if filter_by_date(r.get('review_date', ''), start_date_filter, end_date_filter)]
    
    # Get only negative reviews (bubble <= 3) - limit to first 100 for performance
    negative_reviews = [r for r in filtered_data if r.get('bubble', 0) <= 3][:100]
    
    # Group negative reviews by category
    category_reviews = {}
    categories = ['room_quality', 'service_staff', 'food_dining', 'location', 'facilities', 'digital_experience', 'business_services']
    
    for category in categories:
        category_reviews[category] = []
    
    for review in negative_reviews:
        review_categories = review.get('categories', '')
        if isinstance(review_categories, str):
            # Simplified category parsing - just split by semicolon
            category_list = []
            raw_categories = review_categories.split(';')
            
            for raw_cat in raw_categories:
                clean_cat = raw_cat.lower().strip()
                if clean_cat:
                    # Simple keyword matching for performance
                    if any(keyword in clean_cat for keyword in ['room', 'quality', 'bed', 'sleep', 'comfort', 'cleanliness']):
                        category_list.append('room_quality')
                    elif any(keyword in clean_cat for keyword in ['business', 'corporate', 'meeting', 'conference', 'work', 'professional', 'office', 'executive', 'management', 'administrative']):
                        category_list.append('business_services')
                    elif any(keyword in clean_cat for keyword in ['service', 'staff', 'concierge', 'reception', 'hospitality', 'helpful', 'friendly']):
                        category_list.append('service_staff')
                    elif any(keyword in clean_cat for keyword in ['food', 'dining', 'restaurant', 'breakfast', 'meal', 'cuisine', 'bar']):
                        category_list.append('food_dining')
                    elif any(keyword in clean_cat for keyword in ['location', 'area', 'neighborhood', 'access', 'convenient', 'central', 'near']):
                        category_list.append('location')
                    elif any(keyword in clean_cat for keyword in ['facility', 'facilities', 'amenity', 'amenities', 'pool', 'gym', 'spa', 'fitness', 'wellness', 'equipment', 'infrastructure']):
                        category_list.append('facilities')
                    elif any(keyword in clean_cat for keyword in ['digital', 'online', 'app', 'wifi', 'internet', 'technology', 'booking', 'mobile', 'web', 'electronic']):
                        category_list.append('digital_experience')
            
            # If no specific categories found, default to room_quality
            if not category_list:
                category_list = ['room_quality']
            
            # Add review to each identified category
            for category in category_list:
                if category in category_reviews:
                    category_reviews[category].append(review)
    
    # Limit results to prevent overwhelming the UI
    limited_category_reviews = {}
    for category, reviews in category_reviews.items():
        limited_category_reviews[category] = reviews[:10]  # Show first 10 negative reviews per category
    
    return jsonify({
        'category_reviews': limited_category_reviews,
        'total_negative_reviews': len(negative_reviews)
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
