'use client';

import { useEffect, useState } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import api from '@/utils/api';
import PersonaSelector from '@/app/components/PersonaSelector';

interface Chat {
    id: string;
    title: string;
    persona_id?: string;
    created_at: string;
    updated_at: string;
}

interface Message {
    id: string;
    sender_type: 'user' | 'assistant';
    content: string;
    created_at: string;
}

export default function ChatPage() {
    const { user, loading: authLoading, logout } = useAuth();
    const router = useRouter();
    const [chats, setChats] = useState<Chat[]>([]);
    const [currentChat, setCurrentChat] = useState<Chat | null>(null);
    const [messages, setMessages] = useState<Message[]>([]);
    const [newMessage, setNewMessage] = useState('');
    const [loading, setLoading] = useState(false);
    const [sending, setSending] = useState(false);
    const [showUserMenu, setShowUserMenu] = useState(false);
    const [selectedPersonaId, setSelectedPersonaId] = useState<string | undefined>();
    const [showNewChatModal, setShowNewChatModal] = useState(false);
    const [newChatTitle, setNewChatTitle] = useState('');
    const [openMenuChatId, setOpenMenuChatId] = useState<string | null>(null);
    const [editingChat, setEditingChat] = useState<Chat | null>(null);
    const [editChatTitle, setEditChatTitle] = useState('');

    useEffect(() => {
        if (!authLoading && !user) {
            router.push('/login');
        } else if (user) {
            loadChats();
        }
    }, [user, authLoading, router]);

    // Handle URL parameter to auto-select a chat
    useEffect(() => {
        const params = new URLSearchParams(window.location.search);
        const chatId = params.get('id');
        
        if (chatId && chats.length > 0) {
            const chat = chats.find(c => c.id === chatId);
            if (chat && (!currentChat || currentChat.id !== chatId)) {
                selectChat(chat);
                // Clear the URL parameter after selecting
                window.history.replaceState({}, '', '/chat');
            }
        }
    }, [chats, currentChat]);

    const loadChats = async () => {
        try {
            setLoading(true);
            const response = await api.get('/chats');
            setChats(response.data);

            if (response.data.length > 0 && !currentChat) {
                selectChat(response.data[0]);
            }
        } catch (error) {
            console.error('Failed to load chats:', error);
        } finally {
            setLoading(false);
        }
    };

    const selectChat = async (chat: Chat) => {
        setCurrentChat(chat);
        setSelectedPersonaId(chat.persona_id);
        try {
            const response = await api.get(`/chats/${chat.id}/messages`);
            setMessages(response.data);
        } catch (error) {
            console.error('Failed to load messages:', error);
        }
    };

    const createNewChat = async () => {
        if (!newChatTitle.trim()) {
            return;
        }

        try {
            const response = await api.post('/chats', {
                title: newChatTitle.trim(),
                persona_id: selectedPersonaId
            });
            const newChat = response.data;
            setChats([newChat, ...chats]);
            setCurrentChat(newChat);
            setMessages([]);
            setShowNewChatModal(false);
            setNewChatTitle('');
        } catch (error) {
            console.error('Failed to create chat:', error);
        }
    };

    const handleEditChat = async () => {
        if (!editingChat || !editChatTitle.trim()) return;

        try {
            await api.patch(`/chats/${editingChat.id}`, { title: editChatTitle.trim() });
            setChats(chats.map(c => c.id === editingChat.id ? { ...c, title: editChatTitle.trim() } : c));
            if (currentChat?.id === editingChat.id) {
                setCurrentChat({ ...currentChat, title: editChatTitle.trim() });
            }
            setEditingChat(null);
            setEditChatTitle('');
        } catch (error) {
            console.error('Failed to edit chat:', error);
        }
    };

    const handleDeleteChat = async (chatId: string) => {
        const confirmed = window.confirm('Are you sure you want to delete this conversation? This action cannot be undone.');
        if (!confirmed) return;

        try {
            console.log('Deleting chat:', chatId);
            const response = await api.delete(`/chats/${chatId}`);
            console.log('Delete response:', response);

            // Update chats list
            setChats(chats.filter(c => c.id !== chatId));

            // Clear current chat if it's the one being deleted
            if (currentChat?.id === chatId) {
                setCurrentChat(null);
                setMessages([]);
            }

            console.log('Chat deleted successfully');
        } catch (error: any) {
            console.error('Failed to delete chat:', error);
            console.error('Error details:', error.response?.data);
            alert('Failed to delete conversation. Please try again.');
        }
    };

    const handlePersonaChange = async (personaId: string) => {
        setSelectedPersonaId(personaId);
        if (currentChat) {
            try {
                await api.patch(`/chats/${currentChat.id}`, { persona_id: personaId });
                // Update local chat state
                setCurrentChat({ ...currentChat, persona_id: personaId });
                // Update in chats list
                setChats(chats.map(c => c.id === currentChat.id ? { ...c, persona_id: personaId } : c));
            } catch (error) {
                console.error('Failed to update persona:', error);
            }
        }
    };

    const sendMessage = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!newMessage.trim() || !currentChat || sending) return;

        const messageContent = newMessage;
        setNewMessage('');
        setSending(true);

        const tempUserMessage: Message = {
            id: 'temp-' + Date.now(),
            sender_type: 'user',
            content: messageContent,
            created_at: new Date().toISOString(),
        };
        setMessages([...messages, tempUserMessage]);

        try {
            const response = await api.post(`/chats/${currentChat.id}/messages`, {
                content: messageContent,
            });

            setMessages(prev => [
                ...prev.filter(m => m.id !== tempUserMessage.id),
                {
                    id: response.data.message_id,
                    sender_type: 'user',
                    content: messageContent,
                    created_at: new Date().toISOString(),
                },
                {
                    id: 'ai-' + Date.now(),
                    sender_type: 'assistant',
                    content: response.data.response.answer,
                    created_at: new Date().toISOString(),
                },
            ]);

            loadChats();
        } catch (error) {
            console.error('Failed to send message:', error);
            setMessages(prev => prev.filter(m => m.id !== tempUserMessage.id));
        } finally {
            setSending(false);
        }
    };

    if (authLoading || !user) {
        return (
            <div className="flex items-center justify-center min-h-screen bg-[#E8E3D8]">
                <div className="text-center">
                    <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-[#D4A574] mx-auto"></div>
                    <p className="mt-4 text-[#6B6358]">Loading...</p>
                </div>
            </div>
        );
    }

    return (
        <div className="flex h-screen bg-[#F5F1E8]">
            {/* Sidebar */}
            <div className="w-80 bg-[#FFF9ED] border-r border-[#E5DCC8] flex flex-col">
                {/* Header with Logo */}
                <div className="p-6 border-b border-[#E5DCC8]">
                    <div className="flex items-center gap-3 mb-6">
                        <div className="w-10 h-10 rounded-xl bg-[#D4A574] flex items-center justify-center">
                            <span className="text-white text-xl font-bold">T</span>
                        </div>
                        <h1 className="text-xl font-bold text-[#3E3832]">ThoughtMate</h1>
                    </div>

                    <button
                        onClick={() => setShowNewChatModal(true)}
                        className="w-full bg-[#D4A574] text-white px-4 py-3 rounded-xl hover:bg-[#C49563] transition-all shadow-sm hover:shadow-md flex items-center justify-center gap-2 font-medium"
                    >
                        <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                        </svg>
                        New Conversation
                    </button>
                </div>

                {/* Navigation */}
                <div className="px-4 py-3 border-b border-[#E5DCC8]">
                    <nav className="flex gap-2">
                        <Link
                            href="/chat"
                            className="flex-1 px-4 py-2 rounded-lg bg-[#F0EBE0] text-[#D4A574] font-medium text-sm transition-colors"
                        >
                            💬 Chat
                        </Link>
                        <Link
                            href="/library"
                            className="flex-1 px-4 py-2 rounded-lg text-[#6B6358] hover:bg-[#F0EBE0] font-medium text-sm transition-colors"
                        >
                            📚 Library
                        </Link>
                    </nav>
                </div>

                {/* Chat List */}
                <div className="flex-1 overflow-y-auto">
                    {loading ? (
                        <div className="p-4 text-center text-[#9B8F7E] text-sm">Loading chats...</div>
                    ) : chats.length === 0 ? (
                        <div className="p-6 text-center">
                            <div className="w-16 h-16 rounded-full bg-[#E8D5B7] flex items-center justify-center mx-auto mb-3">
                                <svg className="w-8 h-8 text-[#D4A574]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                                </svg>
                            </div>
                            <p className="text-sm text-[#6B6358] font-medium">No conversations yet</p>
                            <p className="text-xs text-[#9B8F7E] mt-1">Start a new chat to begin</p>
                        </div>
                    ) : (
                        <div className="space-y-1 p-3">
                            {chats.map((chat) => (
                                <div key={chat.id} className="relative">
                                    <div
                                        className={`w-full text-left px-4 py-3 rounded-lg transition-all cursor-pointer ${currentChat?.id === chat.id
                                            ? 'bg-[#F0EBE0] border-2 border-[#E5DCC8] shadow-sm'
                                            : 'hover:bg-[#F5F1E8] border-2 border-transparent'
                                            }`}
                                    >
                                        <div className="flex items-center justify-between gap-2">
                                            <div
                                                className="flex-1 min-w-0"
                                                onClick={() => selectChat(chat)}
                                            >
                                                <div className="font-medium text-[#3E3832] truncate text-sm">
                                                    {chat.title || 'New Conversation'}
                                                </div>
                                                <div className="text-xs text-[#9B8F7E] mt-1 flex items-center gap-2">
                                                    <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                                                    </svg>
                                                    {new Date(chat.updated_at).toLocaleDateString()}
                                                </div>
                                            </div>
                                            <button
                                                onClick={(e) => {
                                                    e.stopPropagation();
                                                    setOpenMenuChatId(openMenuChatId === chat.id ? null : chat.id);
                                                }}
                                                className="p-1 hover:bg-[#E8D5B7] rounded transition-colors"
                                            >
                                                <svg className="w-4 h-4 text-[#6B6358]" fill="currentColor" viewBox="0 0 24 24">
                                                    <path d="M12 8c1.1 0 2-.9 2-2s-.9-2-2-2-2 .9-2 2 .9 2 2 2zm0 2c-1.1 0-2 .9-2 2s.9 2 2 2 2-.9 2-2-.9-2-2-2zm0 6c-1.1 0-2 .9-2 2s.9 2 2 2 2-.9 2-2-.9-2-2-2z" />
                                                </svg>
                                            </button>
                                        </div>
                                    </div>

                                    {/* Dropdown Menu */}
                                    {openMenuChatId === chat.id && (
                                        <div className="absolute right-2 top-12 bg-[#FFF9ED] rounded-lg shadow-lg border border-[#E5DCC8] py-1 z-10 min-w-[150px]">
                                            <button
                                                onClick={() => {
                                                    setEditingChat(chat);
                                                    setEditChatTitle(chat.title);
                                                    setOpenMenuChatId(null);
                                                }}
                                                className="w-full px-4 py-2 text-left text-sm text-[#3E3832] hover:bg-[#F5F1E8] flex items-center gap-2"
                                            >
                                                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                                                </svg>
                                                Edit
                                            </button>
                                            <button
                                                onClick={() => {
                                                    handleDeleteChat(chat.id);
                                                    setOpenMenuChatId(null);
                                                }}
                                                className="w-full px-4 py-2 text-left text-sm text-red-600 hover:bg-red-50 flex items-center gap-2"
                                            >
                                                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                                                </svg>
                                                Delete
                                            </button>
                                        </div>
                                    )}
                                </div>
                            ))}
                        </div>
                    )}
                </div>

                {/* User Profile */}
                <div className="p-4 border-t border-[#E5DCC8] bg-[#F5F1E8]">
                    <div className="relative">
                        <button
                            onClick={() => setShowUserMenu(!showUserMenu)}
                            className="w-full flex items-center gap-3 p-3 rounded-xl hover:bg-[#FFF9ED] transition-all"
                        >
                            <div className="w-10 h-10 rounded-full bg-[#D4A574] flex items-center justify-center text-white font-semibold shadow-sm">
                                {user.name?.[0]?.toUpperCase() || user.email[0].toUpperCase()}
                            </div>
                            <div className="flex-1 min-w-0 text-left">
                                <div className="font-medium text-[#3E3832] truncate text-sm">
                                    {user.name || 'User'}
                                </div>
                                <div className="text-xs text-[#9B8F7E] truncate">{user.email}</div>
                            </div>
                            <svg className={`w-5 h-5 text-[#9B8F7E] transition-transform ${showUserMenu ? 'rotate-180' : ''}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                            </svg>
                        </button>

                        {showUserMenu && (
                            <div className="absolute bottom-full left-0 right-0 mb-2 bg-[#FFF9ED] rounded-xl shadow-lg border border-[#E5DCC8] overflow-hidden">
                                <button
                                    onClick={() => {
                                        setShowUserMenu(false);
                                        logout();
                                    }}
                                    className="w-full px-4 py-3 text-left text-sm text-red-600 hover:bg-red-50 transition-colors flex items-center gap-2"
                                >
                                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
                                    </svg>
                                    Sign Out
                                </button>
                            </div>
                        )}
                    </div>
                </div>
            </div>

            {/* Main Chat Area */}
            <div className="flex-1 flex flex-col bg-[#E8E3D8]">
                {currentChat ? (
                    <>
                        {/* Chat Header with Persona Selector */}
                        <div className="bg-[#FFF9ED]/80 backdrop-blur-sm border-b border-[#E5DCC8] px-8 py-5 shadow-sm">
                            <div className="flex items-center justify-between">
                                <div>
                                    <h2 className="text-xl font-semibold text-[#3E3832]">
                                        {currentChat.title || 'New Conversation'}
                                    </h2>
                                    <p className="text-sm text-[#9B8F7E] mt-1">AI-powered thought partner</p>
                                </div>

                                {/* Persona Selector */}
                                <PersonaSelector
                                    currentPersonaId={selectedPersonaId || currentChat.persona_id}
                                    onPersonaChange={handlePersonaChange}
                                />
                            </div>
                        </div>

                        {/* Messages */}
                        <div className="flex-1 overflow-y-auto p-8 space-y-6">
                            {messages.length === 0 ? (
                                <div className="text-center mt-20">
                                    <div className="w-20 h-20 rounded-full bg-[#E8D5B7] flex items-center justify-center mx-auto mb-4">
                                        <svg className="w-10 h-10 text-[#D4A574]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                                        </svg>
                                    </div>
                                    <h3 className="text-lg font-semibold text-[#3E3832] mb-2">Start a conversation</h3>
                                    <p className="text-[#6B6358]">Share your thoughts and let's explore them together</p>
                                </div>
                            ) : (
                                messages.map((message) => (
                                    <div
                                        key={message.id}
                                        className={`flex ${message.sender_type === 'user' ? 'justify-end' : 'justify-start'}`}
                                    >
                                        <div
                                            className={`max-w-3xl px-6 py-4 rounded-2xl shadow-sm ${message.sender_type === 'user'
                                                ? 'bg-[#D4A574] text-white'
                                                : 'bg-[#FFF9ED] border border-[#E5DCC8] text-[#3E3832]'
                                                }`}
                                        >
                                            <p className="whitespace-pre-wrap leading-relaxed">{message.content}</p>
                                        </div>
                                    </div>
                                ))
                            )}
                            {sending && (
                                <div className="flex justify-start">
                                    <div className="max-w-3xl px-6 py-4 rounded-2xl bg-[#FFF9ED] border border-[#E5DCC8] shadow-sm">
                                        <div className="flex items-center gap-1 px-6 py-4">
                                            <div className="w-2 h-2 bg-[#D4A574] rounded-full animate-bounce"></div>
                                            <div className="w-2 h-2 bg-[#D4A574] rounded-full animate-bounce" style={{ animationDelay: '0.1s' }}></div>
                                            <div className="w-2 h-2 bg-[#D4A574] rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
                                        </div>
                                    </div>
                                </div>
                            )}
                        </div>

                        {/* Message Input - FIXED STYLING */}
                        <div className="bg-[#FFF9ED]/80 backdrop-blur-sm border-t border-[#E5DCC8] p-6">
                            <form onSubmit={sendMessage} className="max-w-4xl mx-auto">
                                <div className="flex gap-3">
                                    <input
                                        type="text"
                                        value={newMessage}
                                        onChange={(e) => setNewMessage(e.target.value)}
                                        placeholder="Share your thoughts..."
                                        disabled={sending}
                                        className="flex-1 px-6 py-4 border-2 border-[#E5DCC8] rounded-2xl focus:outline-none focus:ring-2 focus:ring-[#D4A574] focus:border-transparent disabled:opacity-50 disabled:cursor-not-allowed transition-all bg-[#FFF9ED] shadow-sm text-[#3E3832] placeholder-[#9B8F7E]"
                                    />
                                    <button
                                        type="submit"
                                        disabled={!newMessage.trim() || sending}
                                        className="px-8 py-4 bg-[#D4A574] text-white rounded-2xl hover:bg-[#C49563] focus:outline-none focus:ring-2 focus:ring-[#D4A574] disabled:opacity-50 disabled:cursor-not-allowed transition-all shadow-sm hover:shadow-md font-medium"
                                    >
                                        <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
                                        </svg>
                                    </button>
                                </div>
                            </form>
                        </div>
                    </>
                ) : (
                    <div className="flex-1 flex items-center justify-center">
                        <div className="text-center">
                            <div className="w-24 h-24 rounded-full bg-[#E8D5B7] flex items-center justify-center mx-auto mb-6">
                                <svg className="w-12 h-12 text-[#D4A574]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                                </svg>
                            </div>
                            <h3 className="text-xl font-semibold text-[#3E3832] mb-2">Select a chat to start</h3>
                            <p className="text-[#6B6358]">Or create a new conversation to begin</p>
                        </div>
                    </div>
                )}
            </div>

            {/* New Chat Modal */}
            {showNewChatModal && (
                <>
                    <div
                        className="fixed inset-0 bg-black/50 z-40"
                        onClick={() => setShowNewChatModal(false)}
                    />

                    <div className="fixed inset-0 flex items-center justify-center z-50 p-4">
                        <div className="bg-[#FFF9ED] rounded-2xl shadow-2xl max-w-md w-full p-6">
                            <h2 className="text-xl font-bold text-[#3E3832] mb-2">New Conversation</h2>
                            <p className="text-sm text-[#6B6358] mb-6">Give your conversation a meaningful name</p>

                            <form onSubmit={(e) => { e.preventDefault(); createNewChat(); }}>
                                <input
                                    type="text"
                                    value={newChatTitle}
                                    onChange={(e) => setNewChatTitle(e.target.value)}
                                    placeholder="e.g., Career Planning, Project Ideas..."
                                    autoFocus
                                    className="w-full px-4 py-3 border-2 border-[#E5DCC8] rounded-xl focus:outline-none focus:ring-2 focus:ring-[#D4A574] focus:border-transparent text-[#3E3832] placeholder-[#9B8F7E] mb-6"
                                    required
                                />

                                <div className="flex gap-3">
                                    <button
                                        type="button"
                                        onClick={() => {
                                            setShowNewChatModal(false);
                                            setNewChatTitle('');
                                        }}
                                        className="flex-1 px-4 py-3 border-2 border-[#E5DCC8] text-[#3E3832] rounded-xl hover:bg-[#F5F1E8] transition-all font-medium"
                                    >
                                        Cancel
                                    </button>
                                    <button
                                        type="submit"
                                        disabled={!newChatTitle.trim()}
                                        className="flex-1 px-4 py-3 bg-[#D4A574] text-white rounded-xl hover:bg-[#C49563] transition-all shadow-sm hover:shadow-md font-medium disabled:opacity-50 disabled:cursor-not-allowed"
                                    >
                                        Create
                                    </button>
                                </div>
                            </form>
                        </div>
                    </div>
                </>
            )}

            {/* Edit Chat Modal */}
            {editingChat && (
                <>
                    <div
                        className="fixed inset-0 bg-black/50 z-40"
                        onClick={() => {
                            setEditingChat(null);
                            setEditChatTitle('');
                        }}
                    />

                    <div className="fixed inset-0 flex items-center justify-center z-50 p-4">
                        <div className="bg-[#FFF9ED] rounded-2xl shadow-2xl max-w-md w-full p-6">
                            <h2 className="text-xl font-bold text-[#3E3832] mb-2">Edit Conversation</h2>
                            <p className="text-sm text-[#6B6358] mb-6">Update the conversation name</p>

                            <form onSubmit={(e) => { e.preventDefault(); handleEditChat(); }}>
                                <input
                                    type="text"
                                    value={editChatTitle}
                                    onChange={(e) => setEditChatTitle(e.target.value)}
                                    placeholder="Conversation name..."
                                    autoFocus
                                    className="w-full px-4 py-3 border-2 border-[#E5DCC8] rounded-xl focus:outline-none focus:ring-2 focus:ring-[#D4A574] focus:border-transparent text-[#3E3832] placeholder-[#9B8F7E] mb-6"
                                    required
                                />

                                <div className="flex gap-3">
                                    <button
                                        type="button"
                                        onClick={() => {
                                            setEditingChat(null);
                                            setEditChatTitle('');
                                        }}
                                        className="flex-1 px-4 py-3 border-2 border-[#E5DCC8] text-[#3E3832] rounded-xl hover:bg-[#F5F1E8] transition-all font-medium"
                                    >
                                        Cancel
                                    </button>
                                    <button
                                        type="submit"
                                        disabled={!editChatTitle.trim()}
                                        className="flex-1 px-4 py-3 bg-[#D4A574] text-white rounded-xl hover:bg-[#C49563] transition-all shadow-sm hover:shadow-md font-medium disabled:opacity-50 disabled:cursor-not-allowed"
                                    >
                                        Save
                                    </button>
                                </div>
                            </form>
                        </div>
                    </div>
                </>
            )}
        </div>
    );
}


