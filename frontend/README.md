# ThoughtMate Frontend

A Next.js web application for ThoughtMate - your AI-powered thought partner.

## Features

- ✅ User Authentication (Sign up / Sign in)
- ✅ JWT Token Management with Auto-refresh
- ✅ Chat Interface with Sidebar
- ✅ Real-time Messaging
- ✅ Chat History
- ✅ Responsive Design

## Prerequisites

- Node.js 18+ installed
- ThoughtMate backend running on `http://localhost:8000`

## Setup Instructions

### 1. Install Dependencies

```bash
cd frontend
npm install
```

### 2. Configure Environment

Create a `.env.local` file in the `frontend` directory:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### 3. Run the Development Server

```bash
npm run dev
```

The application will be available at [http://localhost:3000](http://localhost:3000)

## Project Structure

```
frontend/
├── app/
│   ├── layout.tsx          # Root layout with AuthProvider
│   ├── page.tsx             # Home page (redirects to chat/login)
│   ├── login/
│   │   └── page.tsx         # Login page
│   ├── signup/
│   │   └── page.tsx         # Signup page
│   └── chat/
│       └── page.tsx         # Main chat interface
├── contexts/
│   └── AuthContext.tsx      # Authentication context provider
├── utils/
│   └── api.ts               # Axios API client with interceptors
└── public/                  # Static assets
```

## Usage

### 1. Sign Up

- Navigate to [http://localhost:3000/signup](http://localhost:3000/signup)
- Enter your name, email, and password
- Click "Create Account"

### 2. Sign In

- Navigate to [http://localhost:3000/login](http://localhost:3000/login)
- Enter your email and password
- Click "Sign In"

### 3. Chat

- After logging in, you'll be redirected to the chat interface
- Click "New Chat" to create a new conversation
- Type your message and press Enter or click Send
- Your chat history appears in the left sidebar
- Click on any previous chat to view its messages

## API Integration

The frontend connects to the following backend endpoints:

### Authentication
- `POST /auth/register` - Create new account
- `POST /auth/login` - Sign in
- `POST /auth/refresh` - Refresh access token
- `GET /auth/me` - Get current user

### Chats
- `GET /chats` - List all chats
- `POST /chats` - Create new chat
- `GET /chats/{chat_id}` - Get specific chat
- `GET /chats/{chat_id}/messages` - Get chat messages
- `POST /chats/{chat_id}/messages` - Send message

## Features in Detail

### Authentication System
- JWT-based authentication with access and refresh tokens
- Automatic token refresh on 401 responses
- Secure token storage in localStorage
- Protected routes that redirect to login if not authenticated

### Chat Interface
- **Sidebar**: Shows all your conversations with timestamps
- **Main Area**: Displays messages in the selected chat
- **Message Input**: Type and send messages
- **Real-time Updates**: Messages appear immediately
- **Loading States**: Visual feedback during API calls

### Design
- Modern, clean UI with Tailwind CSS
- Gradient backgrounds for auth pages
- Smooth transitions and hover effects
- Responsive layout (works on mobile and desktop)
- Loading spinners and error messages

## Troubleshooting

### Backend Connection Issues

If you see connection errors:

1. Make sure the backend is running on `http://localhost:8000`
2. Check that CORS is properly configured in the backend
3. Verify the `.env.local` file has the correct API URL

### Authentication Errors

If login/signup fails:

1. Check the browser console for error messages
2. Verify the backend endpoints are working
3. Ensure the backend database is properly initialized

### Chat Not Loading

If chats don't appear:

1. Check browser console for API errors
2. Verify you're logged in (check localStorage for tokens)
3. Try creating a new chat

## Development

### Running in Development Mode

```bash
npm run dev
```

### Building for Production

```bash
npm run build
npm start
```

### Linting

```bash
npm run lint
```

## Tech Stack

- **Framework**: Next.js 16 (App Router)
- **Language**: TypeScript
- **Styling**: Tailwind CSS
- **HTTP Client**: Axios
- **State Management**: React Context API
- **Authentication**: JWT tokens

## Next Steps

To enhance the application, consider adding:

- [ ] Voice mode integration
- [ ] File upload support
- [ ] Action box for extracted tasks
- [ ] Library view for reflections
- [ ] Persona selection
- [ ] Real-time updates with WebSockets
- [ ] Message markdown rendering
- [ ] Search functionality
- [ ] Settings page
- [ ] Dark mode

## License

This project is part of the ThoughtMate application.
