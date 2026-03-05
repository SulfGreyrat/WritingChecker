# IELTS Writing Grader - Modern UI & Enhanced Features

## Overview

This project is a modernized IELTS Writing assessment tool with a sleek, responsive interface and enhanced functionality. Built with Python Flask backend and modern HTML/CSS/JavaScript frontend, it provides AI-powered essay grading with real-time progress monitoring.

## Key Features

### 🎨 Modern Design
- **Dual Theme Support**: Light and dark themes with smooth transitions
- **Glassmorphism UI**: Modern frosted glass effects with backdrop blur
- **Responsive Layout**: Works seamlessly on desktop, tablet, and mobile devices
- **Gradient Accents**: Beautiful color schemes with accent colors and shadows
- **Typography**: Clean, modern fonts with proper hierarchy

### ⚡ Enhanced User Experience
- **Real-time Progress**: Live progress bar with percentage and status updates
- **Live Status Display**: Shows current student being graded and phase
- **State Restoration**: Automatically restores grading sessions on page refresh
- **Theme Persistence**: Remembers user's theme preference
- **Smooth Animations**: Subtle transitions and hover effects

### 🎛️ Advanced Settings
- **Neural Network Configuration**: Model, temperature, tokens, timeout settings
- **LM Studio Integration**: Configurable local model URL
- **Custom Prompts**: Editable system prompts for Task 1 and Task 2
- **UI Customization**: Theme, font size, and animation preferences
- **Task Templates**: Customizable grading templates

### 📊 Improved History
- **Session Management**: View and manage previous grading sessions
- **Download Options**: Export results as Excel or Word documents
- **Detailed View**: Expand sessions to see individual student results
- **Quick Actions**: One-click downloads and session details

### 💬 Feedback System
- **Optional Feedback**: Toggle detailed feedback generation
- **Rich Display**: Collapsible feedback sections with proper formatting
- **Task-specific**: Separate feedback for Task 1 and Task 2

## Technical Architecture

### Backend (Python/Flask)
- **Modern Python**: Clean, maintainable codebase
- **Error Handling**: Robust error handling with user-friendly messages
- **File Processing**: Efficient DOCX and Excel file handling
- **Progress Tracking**: Real-time progress monitoring
- **Settings Management**: JSON-based configuration system

### Frontend (Modern Web Technologies)
- **CSS-in-JS**: Inline styles with CSS custom properties for theming
- **Vanilla JavaScript**: No framework dependencies for fast loading
- **Responsive Design**: Mobile-first approach with grid layouts
- **Accessibility**: Semantic HTML with proper ARIA labels

## Installation & Setup

### Prerequisites
- Python 3.8+
- LM Studio (for local AI model hosting)
- Required Python packages (see requirements.txt)

### Quick Start
1. Clone the repository
2. Install dependencies: `pip install -r requirements.txt`
3. Start LM Studio and load your IELTS grading model
4. Run the application: `python main.py`
5. Open browser to `http://localhost:5000`

## Configuration

### Settings File
The `settings.json` file contains all configurable options:
- Neural network parameters
- Custom prompts and templates
- UI preferences (theme, font, animations)

### Environment Variables
Optional environment variables for customization:
- `LM_STUDIO_URL`: Custom LM Studio URL
- `PORT`: Custom server port
- `DEBUG`: Enable debug mode

## Usage Guide

### 1. Upload Essays
- Upload DOCX file with student essays
- Optional: Upload Excel template for custom output format
- Enter Task 1 and Task 2 prompts
- Toggle visual inclusion for Task 1 (chart/diagram)

### 2. Configure Settings
- Set session name for organization
- Configure neural network parameters
- Customize prompts if needed
- Choose theme and UI preferences

### 3. Start Grading
- Click "Start Grading" to begin
- Monitor real-time progress in the live monitor
- View individual student results as they complete
- Download results when finished

### 4. Review History
- Access previous grading sessions
- Download results in various formats
- View detailed student performance
- Manage and organize past sessions

## API Endpoints

### Core Endpoints
- `POST /upload` - Upload essays and start grading
- `GET /progress` - Get real-time grading progress
- `GET /history` - Retrieve grading history
- `GET /download/results.{format}` - Download results

### Settings Endpoints
- `GET /settings` - Get current settings
- `POST /settings` - Update settings
- `GET /lm_test` - Test LM Studio connection

### History Endpoints
- `GET /download/session/{id}/{format}` - Download specific session results

## File Structure

```
IELTS-Writing-Grader/
├── main.py              # Main Flask application
├── settings.json        # Configuration settings
├── templates/
│   └── index.html       # Modern frontend interface
├── uploads/             # Temporary file storage
├── outputs/             # Generated result files
├── grading_history.json # Session history data
└── README.md           # This documentation
```

## Browser Compatibility

- **Chrome/Edge**: Full support (recommended)
- **Firefox**: Full support
- **Safari**: Full support
- **Mobile Browsers**: Responsive design with touch support

## Performance Features

- **Lazy Loading**: Images and heavy content load on demand
- **Efficient DOM**: Minimal re-renders with targeted updates
- **Caching**: Browser caching for static assets
- **Optimized CSS**: Efficient CSS with minimal repaints

## Security Considerations

- **File Validation**: Secure file upload with type checking
- **Input Sanitization**: XSS protection for user inputs
- **Local Processing**: All data processed locally, no external API calls
- **Session Isolation**: Each grading session isolated and secure

## Troubleshooting

### Common Issues
1. **LM Studio Connection**: Ensure LM Studio is running and URL is correct
2. **File Upload**: Check file format and size limits
3. **Theme Not Saving**: Clear browser cache and reload
4. **Progress Not Updating**: Check browser console for errors

### Debug Mode
Enable debug mode by setting `DEBUG=true` environment variable for detailed error messages.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is open source and available under the MIT License.

## Support

For issues, questions, or feature requests:
- Create a GitHub issue
- Check the troubleshooting section
- Review the API documentation

---

**Note**: This application is designed for educational use and should be used as a supplementary tool for IELTS writing assessment, not as a replacement for human evaluation.