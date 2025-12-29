'use client';

import { useEffect, useState } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { useRouter } from 'next/navigation';
import api from '@/utils/api';
import Link from 'next/link';

interface Topic {
    id: string;
    name: string;
    description?: string;
    icon?: string;
    color: string;
    message_count: number;
    reflection_count: number;
    action_count: number;
    file_count: number;
    total_items: number;
    created_at: string;
}

export default function LibraryPage() {
    const { user, loading: authLoading, logout } = useAuth();
    const router = useRouter();
    const [topics, setTopics] = useState<Topic[]>([]);
    const [loading, setLoading] = useState(true);
    const [showCreateModal, setShowCreateModal] = useState(false);
    const [newTopicName, setNewTopicName] = useState('');
    const [newTopicDescription, setNewTopicDescription] = useState('');
    const [newTopicColor, setNewTopicColor] = useState('#3B82F6');
    const [creating, setCreating] = useState(false);
    const [showUserMenu, setShowUserMenu] = useState(false);

    useEffect(() => {
        if (!authLoading && !user) {
            router.push('/login');
        } else if (user) {
            loadTopics();
        }
    }, [user, authLoading, router]);

    const loadTopics = async () => {
        try {
            setLoading(true);
            const response = await api.get('/topics');
            setTopics(response.data);
        } catch (error) {
            console.error('Failed to load topics:', error);
        } finally {
            setLoading(false);
        }
    };

    const createTopic = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!newTopicName.trim() || creating) return;

        setCreating(true);
        try {
            await api.post('/topics', {
                name: newTopicName,
                description: newTopicDescription || null,
                color: newTopicColor,
                icon: null,
                sort_order: 0
            });

            setNewTopicName('');
            setNewTopicDescription('');
            setNewTopicColor('#3B82F6');
            setShowCreateModal(false);
            loadTopics();
        } catch (error) {
            console.error('Failed to create topic:', error);
        } finally {
            setCreating(false);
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
        <div className="min-h-screen bg-[#E8E3D8]">
            {/* Header */}
            <div className="bg-[#FFF9ED]/80 backdrop-blur-sm border-b border-[#E5DCC8] shadow-sm sticky top-0 z-10">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
                    <div className="flex items-center justify-between">
                        <div className="flex items-center gap-6">
                            <Link href="/chat" className="flex items-center gap-3">
                                <div className="w-10 h-10 rounded-xl bg-[#D4A574] flex items-center justify-center">
                                    <span className="text-white text-xl font-bold">T</span>
                                </div>
                                <h1 className="text-2xl font-bold text-[#3E3832]">ThoughtMate</h1>
                            </Link>

                            {/* Navigation */}
                            <nav className="flex gap-2 ml-8">
                                <Link
                                    href="/chat"
                                    className="px-4 py-2 rounded-lg text-[#6B6358] hover:bg-[#F0EBE0] font-medium text-sm transition-colors"
                                >
                                    💬 Chat
                                </Link>
                                <Link
                                    href="/library"
                                    className="px-4 py-2 rounded-lg bg-[#F0EBE0] text-[#D4A574] font-medium text-sm transition-colors"
                                >
                                    📚 Library
                                </Link>
                            </nav>
                        </div>

                        <div className="flex items-center gap-4">
                            <button
                                onClick={() => setShowCreateModal(true)}
                                className="bg-[#D4A574] text-white px-6 py-2.5 rounded-xl hover:bg-[#C49563] transition-all shadow-sm hover:shadow-md flex items-center gap-2 font-medium"
                            >
                                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                                </svg>
                                New Topic
                            </button>

                            {/* User Menu */}
                            <div className="relative">
                                <button
                                    onClick={() => setShowUserMenu(!showUserMenu)}
                                    className="flex items-center gap-2 p-2 rounded-xl hover:bg-[#F0EBE0] transition-colors"
                                >
                                    <div className="w-9 h-9 rounded-full bg-[#D4A574] flex items-center justify-center text-white font-semibold text-sm shadow-sm">
                                        {user.name?.[0]?.toUpperCase() || user.email[0].toUpperCase()}
                                    </div>
                                    <svg className={`w-4 h-4 text-[#9B8F7E] transition-transform ${showUserMenu ? 'rotate-180' : ''}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                                    </svg>
                                </button>

                                {showUserMenu && (
                                <div className="absolute right-0 top-full mt-2 w-56 bg-[#FFF9ED] rounded-xl shadow-lg border border-[#E5DCC8] overflow-hidden">
                                    <div className="px-4 py-3 border-b border-[#E5DCC8]">
                                            <p className="text-sm font-medium text-[#3E3832]">{user.name || 'User'}</p>
                                            <p className="text-xs text-[#9B8F7E] truncate">{user.email}</p>
                                        </div>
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
                </div>
            </div>

            {/* Topics Grid */}
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
                <div className="mb-8">
                    <h2 className="text-3xl font-bold text-[#3E3832] mb-2">Your Library</h2>
                    <p className="text-[#6B6358]">Organize your thoughts, conversations, and insights by topic</p>
                </div>

                {loading ? (
                    <div className="text-center py-20">
                        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-[#D4A574] mx-auto"></div>
                        <p className="mt-4 text-[#6B6358]">Loading topics...</p>
                    </div>
                ) : topics.length === 0 ? (
                    <div className="text-center py-20">
                        <div className="w-24 h-24 rounded-full bg-[#E8D5B7] flex items-center justify-center mx-auto mb-6">
                            <svg className="w-12 h-12 text-[#D4A574]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                            </svg>
                        </div>
                        <h3 className="text-xl font-semibold text-[#3E3832] mb-2">No topics yet</h3>
                        <p className="text-[#6B6358] mb-8 max-w-md mx-auto">Create your first topic to start organizing your thoughts and conversations</p>
                        <button
                            onClick={() => setShowCreateModal(true)}
                            className="bg-[#D4A574] text-white px-8 py-3 rounded-xl hover:bg-[#C49563] transition-all shadow-sm hover:shadow-md font-medium"
                        >
                            Create Your First Topic
                        </button>
                    </div>
                ) : (
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                        {topics.map((topic) => (
                            <Link
                                key={topic.id}
                                href={`/library/${topic.id}`}
                                className="group block bg-[#FFF9ED] rounded-2xl border-2 border-[#E5DCC8] hover:border-[#D4A574] transition-all p-6 hover:shadow-xl"
                            >
                                <div className="flex items-start justify-between mb-4">
                                    <div
                                        className="w-14 h-14 rounded-xl flex items-center justify-center text-white text-2xl shadow-sm group-hover:shadow-md transition-shadow"
                                        style={{ backgroundColor: "#e7ccafff" }}
                                    >
                                        {topic.icon || '📘'}
                                    </div>
                                    <div className="text-right">
                                        <span className="text-2xl font-bold text-[#3E3832]">{topic.total_items}</span>
                                        <p className="text-xs text-[#9B8F7E]">items</p>
                                    </div>
                                </div>

                                <h3 className="text-lg font-semibold text-[#3E3832] mb-2 group-hover:text-[#D4A574] transition-colors">
                                    {topic.name}
                                </h3>

                                {topic.description && (
                                    <p className="text-sm text-[#6B6358] mb-4 line-clamp-2 leading-relaxed">
                                        {topic.description}
                                    </p>
                                )}

                                <div className="flex items-center gap-4 text-xs text-[#9B8F7E] pt-4 border-t border-[#E5DCC8]">
                                    {topic.message_count > 0 && (
                                        <span className="flex items-center gap-1">
                                            <span>💬</span> {topic.message_count}
                                        </span>
                                    )}
                                    {topic.reflection_count > 0 && (
                                        <span className="flex items-center gap-1">
                                            <span>💡</span> {topic.reflection_count}
                                        </span>
                                    )}
                                    {topic.action_count > 0 && (
                                        <span className="flex items-center gap-1">
                                            <span>✓</span> {topic.action_count}
                                        </span>
                                    )}
                                    {topic.file_count > 0 && (
                                        <span className="flex items-center gap-1">
                                            <span>📎</span> {topic.file_count}
                                        </span>
                                    )}
                                </div>
                            </Link>
                        ))}
                    </div>
                )}
            </div>

            {/* Create Topic Modal */}
            {showCreateModal && (
                <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4">
                    <div className="bg-[#FFF9ED] rounded-2xl max-w-md w-full p-8 shadow-2xl">
                        <h2 className="text-2xl font-bold text-[#3E3832] mb-6">Create New Topic</h2>

                        <form onSubmit={createTopic} className="space-y-5">
                            <div>
                                <label className="block text-sm font-medium text-[#3E3832] mb-2">
                                    Topic Name *
                                </label>
                                <input
                                    type="text"
                                    value={newTopicName}
                                    onChange={(e) => setNewTopicName(e.target.value)}
                                    placeholder="e.g., Career Planning"
                                    required
                                    className="w-full px-4 py-3 border-2 border-[#E5DCC8] rounded-xl focus:outline-none focus:ring-2 focus:ring-[#D4A574] focus:border-transparent transition-all"
                                />
                            </div>

                            <div>
                                <label className="block text-sm font-medium text-[#3E3832] mb-2">
                                    Description (optional)
                                </label>
                                <textarea
                                    value={newTopicDescription}
                                    onChange={(e) => setNewTopicDescription(e.target.value)}
                                    placeholder="What is this topic about?"
                                    rows={3}
                                    className="w-full px-4 py-3 border-2 border-[#E5DCC8] rounded-xl focus:outline-none focus:ring-2 focus:ring-[#D4A574] focus:border-transparent transition-all resize-none"
                                />
                            </div>

                            <div>
                                <label className="block text-sm font-medium text-[#3E3832] mb-2">
                                    Color
                                </label>
                                <div className="flex items-center gap-3">
                                    <input
                                        type="color"
                                        value={newTopicColor}
                                        onChange={(e) => setNewTopicColor(e.target.value)}
                                        className="w-14 h-14 rounded-xl cursor-pointer border-2 border-[#E5DCC8]"
                                    />
                                    <div className="flex-1">
                                        <p className="text-sm font-medium text-[#3E3832]">{newTopicColor}</p>
                                        <p className="text-xs text-[#9B8F7E]">Choose a color for your topic</p>
                                    </div>
                                </div>
                            </div>

                            <div className="flex gap-3 pt-4">
                                <button
                                    type="button"
                                    onClick={() => {
                                        setShowCreateModal(false);
                                        setNewTopicName('');
                                        setNewTopicDescription('');
                                        setNewTopicColor('#3B82F6');
                                    }}
                                    className="flex-1 px-4 py-3 border-2 border-[#E5DCC8] text-[#3E3832] rounded-xl hover:bg-[#F5F1E8] transition-all font-medium"
                                >
                                    Cancel
                                </button>
                                <button
                                    type="submit"
                                    disabled={!newTopicName.trim() || creating}
                                    className="flex-1 px-4 py-3 bg-[#D4A574] text-white rounded-xl hover:bg-[#C49563] disabled:opacity-50 disabled:cursor-not-allowed transition-all shadow-sm hover:shadow-md font-medium"
                                >
                                    {creating ? 'Creating...' : 'Create Topic'}
                                </button>
                            </div>
                        </form>
                    </div>
                </div>
            )}
        </div>
    );
}


