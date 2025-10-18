# voiceapp/views.py - COMPLETE FILE
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from .models import GBVIncidentReport, VoiceSession, VoiceInput, VoiceInteraction, UserVoicePreference
import json
from datetime import datetime, date, time

# ============================================
# ORIGINAL VOICE ASSISTANT VIEWS
# ============================================

def home(request):
    """Home page for general voice assistant"""
    return render(request, 'home.html')



@csrf_exempt
@require_http_methods(["POST"])
def process_voice_input(request):
    """Process general voice input"""
    try:
        data = json.loads(request.body)
        user_input = data.get('text', '').lower().strip()
        
        if not user_input:
            return JsonResponse({
                'success': False,
                'error': 'No input provided'
            }, status=400)
        
        response_text = generate_response(user_input)
        
        return JsonResponse({
            'success': True,
            'response': response_text,
            'timestamp': datetime.now().isoformat()
        })
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON data'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

def generate_response(user_input):
    """Generate responses for general voice assistant"""
    user_input = user_input.lower()
    
    if any(word in user_input for word in ['hello', 'hi', 'hey', 'greetings']):
        return "Hello! I'm your voice assistant. How can I help you today?"
    
    elif 'your name' in user_input or 'who are you' in user_input:
        return "I'm your voice assistant, here to help you with various tasks. What's your name?"
    
    elif 'time' in user_input:
        current_time = datetime.now().strftime("%I:%M %p")
        return f"The current time is {current_time}."
    
    elif 'date' in user_input or 'today' in user_input:
        current_date = datetime.now().strftime("%B %d, %Y")
        return f"Today is {current_date}."
    
    elif 'weather' in user_input:
        return "I can help you check the weather. What city are you interested in?"
    
    elif any(word in user_input for word in ['calculate', 'plus', 'minus', 'times', 'divide']):
        return "I can help with calculations. Please tell me the math problem you'd like me to solve."
    
    elif 'help' in user_input or 'what can you do' in user_input:
        return "I can help you with: checking the time and date, simple calculations, providing information, answering questions, and having conversations. Just ask me anything!"
    
    elif any(word in user_input for word in ['bye', 'goodbye', 'see you', 'exit']):
        return "Goodbye! It was nice talking to you. Come back anytime!"
    
    elif 'thank' in user_input:
        return "You're welcome! Is there anything else I can help you with?"
    
    elif 'joke' in user_input:
        jokes = [
            "Why don't scientists trust atoms? Because they make up everything!",
            "What do you call a bear with no teeth? A gummy bear!",
            "Why did the scarecrow win an award? He was outstanding in his field!",
            "What do you call a fake noodle? An impasta!"
        ]
        from random import choice
        return choice(jokes)
    
    else:
        return f"I heard you say: '{user_input}'. That's interesting! Can you tell me more, or would you like me to help with something else?"

@csrf_exempt
@require_http_methods(["POST"])
def save_voice_data(request):
    """Save general voice interaction data"""
    try:
        data = json.loads(request.body)
        user_text = data.get('user_text')
        bot_response = data.get('bot_response')
        session_id = data.get('session_id', '')
        
        if not user_text or not bot_response:
            return JsonResponse({
                'success': False,
                'error': 'Missing required data'
            }, status=400)
        
        interaction = VoiceInteraction.objects.create(
            user=request.user if request.user.is_authenticated else None,
            user_text=user_text,
            bot_response=bot_response,
            session_id=session_id
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Interaction saved successfully',
            'interaction_id': interaction.id
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

@require_http_methods(["GET"])
def get_conversation_history(request):
    """Get conversation history"""
    try:
        limit = int(request.GET.get('limit', 10))
        interactions = VoiceInteraction.objects.all()[:limit]
        
        data = [{
            'id': interaction.id,
            'user_text': interaction.user_text,
            'bot_response': interaction.bot_response,
            'timestamp': interaction.timestamp.isoformat()
        } for interaction in interactions]
        
        return JsonResponse({
            'success': True,
            'conversations': data
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)



def report_list(request):
    """List all GBV reports"""
    reports = GBVIncidentReport.objects.all()
    return render(request, 'report_list.html', {'reports': reports})

def create_report(request):
    """Create a new GBV report"""
    report = GBVIncidentReport.objects.create(
        user=request.user if request.user.is_authenticated else None,
        status='draft',
        confidential=True
    )
    return redirect('voice_report', report_id=report.id)

def voice_report(request, report_id):
    """Voice input interface for GBV report"""
    report = get_object_or_404(GBVIncidentReport, id=report_id)
    return render(request, 'voice_report.html', {'report': report})

def view_report(request, report_id):
    """View a completed GBV report"""
    report = get_object_or_404(GBVIncidentReport, id=report_id)
    return render(request, 'report_view.html', {'report': report})

def manual_report(request, report_id):
    """Manual text input interface for GBV report"""
    report = get_object_or_404(GBVIncidentReport, id=report_id)
    return render(request, 'manual_report.html', {'report': report})

@csrf_exempt
@require_http_methods(["POST"])
def start_voice_session(request, report_id):
    """Start a voice input session for a report"""
    try:
        report = get_object_or_404(GBVIncidentReport, id=report_id)

        # Validate that report is set to voice input
        if report.input_method != 'voice':
            return JsonResponse({
                'success': False,
                'error': 'Report is not configured for voice input'
            }, status=400)

        session = VoiceSession.objects.create(report=report)

        next_field = report.get_next_field()
        prompt = get_field_prompt(next_field)

        return JsonResponse({
            'success': True,
            'session_id': session.id,
            'next_field': next_field,
            'prompt': prompt,
            'completion': report.get_completion_percentage()
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def save_voice_input(request, report_id):
    """Save voice input for a specific field"""
    try:
        data = json.loads(request.body)
        report = get_object_or_404(GBVIncidentReport, id=report_id)

        # Validate that report is set to voice input
        if report.input_method != 'voice':
            return JsonResponse({
                'success': False,
                'error': 'Report is not configured for voice input'
            }, status=400)

        field_name = data.get('field_name')
        user_response = data.get('user_response', '').strip()
        session_id = data.get('session_id')

        if not field_name or not user_response:
            return JsonResponse({
                'success': False,
                'error': 'Missing required data'
            }, status=400)

        # Get or create session
        session = None
        if session_id:
            try:
                session = VoiceSession.objects.get(id=session_id, report=report)
            except VoiceSession.DoesNotExist:
                pass

        if not session:
            session = VoiceSession.objects.create(report=report)

        # Save the voice input
        VoiceInput.objects.create(
            report=report,
            session=session,
            field_name=field_name,
            prompt_text=get_field_prompt(field_name),
            user_response=user_response
        )

        # Process special fields
        if field_name == 'incident_date':
            report.incident_date = parse_date_from_speech(user_response)
        elif field_name == 'incident_time':
            report.incident_time = parse_time_from_speech(user_response)
        elif field_name == 'is_anonymous':
            report.is_anonymous = user_response.lower() in ['yes', 'yeah', 'yep', 'anonymous', 'prefer not to say']
        else:
            setattr(report, field_name, user_response)

        # Mark field as completed
        if not report.fields_completed:
            report.fields_completed = []
        if field_name not in report.fields_completed:
            report.fields_completed.append(field_name)

        # Determine urgency based on responses
        if field_name == 'immediate_safety_concern':
            if any(word in user_response.lower() for word in ['danger', 'unsafe', 'threatened', 'critical', 'emergency']):
                report.urgency_level = 'critical'
            elif any(word in user_response.lower() for word in ['concerned', 'worried', 'afraid']):
                report.urgency_level = 'high'

        # Get next field
        next_field = report.get_next_field()

        # Update status if complete
        if next_field is None:
            report.status = 'submitted'
            report.submitted_at = timezone.now()
            session.ended_at = timezone.now()
            session.save()

        report.current_field = next_field or 'completed'
        report.save()

        # Prepare response
        response_data = {
            'success': True,
            'field_saved': field_name,
            'next_field': next_field,
            'completion': report.get_completion_percentage(),
            'is_complete': next_field is None
        }

        if next_field:
            response_data['next_prompt'] = get_field_prompt(next_field)
        else:
            response_data['completion_message'] = "Thank you for sharing this information. Your report has been securely recorded. Support services will be contacted based on the urgency of this situation."

        return JsonResponse(response_data)

    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def save_manual_input(request, report_id):
    """Save manual text input for a specific field"""
    try:
        data = json.loads(request.body)
        report = get_object_or_404(GBVIncidentReport, id=report_id)

        # Validate that report is set to manual input
        if report.input_method != 'manual':
            return JsonResponse({
                'success': False,
                'error': 'Report is not configured for manual input'
            }, status=400)

        field_name = data.get('field_name')
        user_response = data.get('user_response', '').strip()

        if not field_name:
            return JsonResponse({
                'success': False,
                'error': 'Missing required data'
            }, status=400)

        # Process special fields
        if field_name == 'incident_date':
            report.incident_date = parse_date_from_speech(user_response)
        elif field_name == 'incident_time':
            report.incident_time = parse_time_from_speech(user_response)
        elif field_name == 'is_anonymous':
            report.is_anonymous = user_response.lower() in ['yes', 'yeah', 'yep', 'anonymous', 'prefer not to say']
        else:
            setattr(report, field_name, user_response)

        # Mark field as completed
        if not report.fields_completed:
            report.fields_completed = []
        if field_name not in report.fields_completed:
            report.fields_completed.append(field_name)

        # Determine urgency based on responses
        if field_name == 'immediate_safety_concern':
            if any(word in user_response.lower() for word in ['danger', 'unsafe', 'threatened', 'critical', 'emergency']):
                report.urgency_level = 'critical'
            elif any(word in user_response.lower() for word in ['concerned', 'worried', 'afraid']):
                report.urgency_level = 'high'

        # Get next field
        next_field = report.get_next_field()

        # Update status if complete
        if next_field is None:
            report.status = 'submitted'
            report.submitted_at = timezone.now()

        report.current_field = next_field or 'completed'
        report.save()

        # Prepare response
        response_data = {
            'success': True,
            'field_saved': field_name,
            'next_field': next_field,
            'completion': report.get_completion_percentage(),
            'is_complete': next_field is None
        }

        if next_field:
            response_data['next_prompt'] = get_field_prompt(next_field)
        else:
            response_data['completion_message'] = "Thank you for sharing this information. Your report has been securely recorded. Support services will be contacted based on the urgency of this situation."

        return JsonResponse(response_data)

    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def set_input_method(request, report_id):
    """Set the input method for a report"""
    try:
        data = json.loads(request.body)
        report = get_object_or_404(GBVIncidentReport, id=report_id)

        input_method = data.get('input_method')
        if input_method not in ['voice', 'manual']:
            return JsonResponse({
                'success': False,
                'error': 'Invalid input method'
            }, status=400)

        report.input_method = input_method
        report.save()

        return JsonResponse({
            'success': True,
            'input_method': input_method,
            'message': f'Report configured for {input_method} input'
        })

    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@require_http_methods(["GET"])
def get_report_status(request, report_id):
    """Get the current status of a report"""
    try:
        report = get_object_or_404(GBVIncidentReport, id=report_id)
        
        return JsonResponse({
            'success': True,
            'report_id': report.id,
            'status': report.status,
            'completion': report.get_completion_percentage(),
            'current_field': report.current_field,
            'fields_completed': report.fields_completed or [],
            'urgency_level': report.urgency_level,
            'created_at': report.created_at.isoformat()
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

def get_field_prompt(field_name):
    """Return trauma-informed, calm prompts for each field"""
    prompts = {
        'is_anonymous': "Welcome to the Gender-Based Violence reporting system. Your safety and privacy are our priority. Would you like to remain anonymous? You can say yes or no. All reports are confidential.",
        
        'incident_type': "Thank you. I understand this may be difficult to talk about. Please tell me what type of incident occurred. You can say physical violence, sexual violence, emotional abuse, economic abuse, harassment, or other.",
        
        'incident_date': "I appreciate you sharing this. When did this incident happen? You can say today, yesterday, or provide a specific date.",
        
        'incident_time': "What time did this occur? You can provide an approximate time if you're not certain.",
        
        'incident_location': "Where did this incident take place? You can be as specific or general as you feel comfortable.",
        
        'incident_description': "I know this is difficult. Please describe what happened, in as much or as little detail as you're comfortable sharing. Take your time.",
        
        'survivor_age_range': "What is the age range of the person who experienced this? You can say child, teenager, young adult, adult, or elderly.",
        
        'survivor_gender': "What is the gender identity of the person affected?",
        
        'perpetrator_description': "If you know anything about the person who did this, please share. This could include their relationship to the survivor, approximate age, or any identifying information. Say none if not known.",
        
        'witnesses_present': "Were there any witnesses present during this incident? Please describe who was there, or say none if no one else was present.",
        
        'immediate_safety_concern': "This is very important. Is the person currently safe? Are they in immediate danger? Please tell me about the current safety situation.",
        
        'medical_attention_needed': "Does the person need medical attention? This could be for injuries, emergency contraception, or other health concerns.",
        
        'police_contacted': "Have the police been contacted about this incident? Please say yes, no, or if you're not sure.",
        
        'support_requested': "What kind of support or services are needed? This could include shelter, counseling, legal assistance, medical care, or other services.",
        
        'additional_information': "Is there any other information you would like to share that might be important? If not, you can say nothing more or no."
    }
    return prompts.get(field_name, "Please provide your response.")

def parse_date_from_speech(speech_text):
    """Parse date from natural speech"""
    speech_lower = speech_text.lower().strip()
    
    # Handle "today"
    if 'today' in speech_lower or 'right now' in speech_lower:
        return date.today()
    
    # Handle "yesterday"
    if 'yesterday' in speech_lower:
        from datetime import timedelta
        return date.today() - timedelta(days=1)
    
    # Handle "last week" or "week ago"
    if 'last week' in speech_lower or 'week ago' in speech_lower:
        from datetime import timedelta
        return date.today() - timedelta(days=7)
    
    # Handle "X days ago"
    if 'days ago' in speech_lower:
        import re
        numbers = re.findall(r'\d+', speech_text)
        if numbers:
            from datetime import timedelta
            return date.today() - timedelta(days=int(numbers[0]))
    
    # Parse specific dates
    import re
    month_names = {
        'january': 1, 'february': 2, 'march': 3, 'april': 4,
        'may': 5, 'june': 6, 'july': 7, 'august': 8,
        'september': 9, 'october': 10, 'november': 11, 'december': 12
    }
    
    for month_name, month_num in month_names.items():
        if month_name in speech_lower:
            numbers = re.findall(r'\d+', speech_text)
            if len(numbers) >= 1:
                day = int(numbers[0])
                year = int(numbers[1]) if len(numbers) > 1 and int(numbers[1]) > 31 else date.today().year
                try:
                    return date(year, month_num, day)
                except ValueError:
                    pass
    
    # Default to today if parsing fails
    return date.today()

def parse_time_from_speech(speech_text):
    """Parse time from natural speech"""
    speech_lower = speech_text.lower().strip()
    
    # Handle common phrases
    time_mappings = {
        'morning': time(9, 0),
        'afternoon': time(14, 0),
        'evening': time(18, 0),
        'night': time(21, 0),
        'midnight': time(0, 0),
        'noon': time(12, 0),
    }
    
    for phrase, time_val in time_mappings.items():
        if phrase in speech_lower:
            return time_val
    
    # Try to parse actual times
    import re
    time_pattern = r'(\d{1,2})\s*(?::(\d{2}))?\s*(am|pm)?'
    match = re.search(time_pattern, speech_lower)
    
    if match:
        hour = int(match.group(1))
        minute = int(match.group(2)) if match.group(2) else 0
        meridiem = match.group(3)
        
        if meridiem == 'pm' and hour != 12:
            hour += 12
        elif meridiem == 'am' and hour == 12:
            hour = 0
        
        try:
            return time(hour, minute)
        except ValueError:
            pass
    
    return None

@csrf_exempt
@require_http_methods(["POST"])
def edit_field(request, report_id):
    """Allow editing a specific field"""
    try:
        data = json.loads(request.body)
        report = get_object_or_404(GBVIncidentReport, id=report_id)
        
        field_name = data.get('field_name')
        
        if field_name and hasattr(report, field_name):
            prompt = get_field_prompt(field_name)
            return JsonResponse({
                'success': True,
                'field_name': field_name,
                'prompt': prompt,
                'current_value': str(getattr(report, field_name, ''))
            })
        
        return JsonResponse({
            'success': False,
            'error': 'Invalid field name'
        }, status=400)
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)