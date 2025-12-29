'use client';

import { useEffect, useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { useAuth } from '@/contexts/AuthContext';
import api from '@/utils/api';
import Link from 'next/link';

interface Topic {
    id: string;
    name: string;
    description?: string;
    color: string;
    total_items: number;
}

interface TopicItem {
    id: string;
    item_type: string;
    item_id: string;
    title?: string;
    content?: string;
    created_at: string;
    confidence_score?: number;
    source: string;
    chat_id?: string;
}

export default function TopicDetailPage() {
    const params = useParams();
    const router = useRouter();
    const { user, loading: authLoading, logout } = useAuth();
    const [topic, setTopic] = useState<Topic | null>(null);
    const [items, setItems] = useState<TopicItem[]>([]);
    const [loading, setLoading] = useState(true);
    const [filter, setFilter] = useState<string>('all');
    const [showUserMenu, setShowUserMenu] = useState(false);

    useEffect(() => {
        if (!authLoading && !user) {
            router.push('/login');
        } else if (user && params.id) {
            loadTopicDetails();
        }
    }, [user, authLoading, params.id, router]);

    const loadTopicDetails = async () => {
        try {
            setLoading(true);
            const [topicResponse, itemsResponse] = await Promise.all([
                api.get(`/topics/${params.id}`),
                api.get(`/topics/${params.id}/items`)
            ]);

            setTopic(topicResponse.data);
            setItems(itemsResponse.data);
        } catch (error) {
            console.error('Failed to load topic details:', error);
        } finally {
            setLoading(false);
        }
    };

    const getFilteredItems = () => {
        if (filter === 'all') return items;
        return items.filter(item => item.item_type === filter);
    };

    const getItemIcon = (type: string) => {
        switch (type) {
            case 'message': return '💬';
            case 'reflection': return '💡';
            case 'action': return '✓';
            case 'file': return '📎';
            default: return '📄';
        }
    };

    const getItemTypeLabel = (type: string) => {
        switch (type) {
            case 'message': return 'Message';
            case 'reflection': return 'Reflection';
            case 'action': return 'Action';
            case 'file': return 'File';
            default: return type;
        }
    };

    if (authLoading || !user || loading) {
        return (
            <div className="flex items-center justify-center min-h-screen bg-[#E8E3D8]">
                <div className="text-center">
                    <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-[#D4A574] mx-auto"></div>
                    <p className="mt-4 text-[#6B6358]">Loading...</p>
                </div>
            </div>
        );
    }

    if (!topic) {
        return (
            <div className="flex items-center justify-center min-h-screen bg-[#E8E3D8]">
                <div className="text-center">
                    <p className="text-[#6B6358] mb-4">Topic not found</p>
                    <Link href="/library" className="text-[#D4A574] hover:underline font-medium">
                        ← Back to Library
                    </Link>
                </div>
            </div>
        );
    }

    const filteredItems = getFilteredItems();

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

            {/* Topic Header */}
            <div className="bg-[#FFF9ED] border-b border-[#E5DCC8]">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
                    <Link
                        href="/library"
                        className="text-sm text-[#6B6358] hover:text-[#3E3832] mb-6 inline-flex items-center gap-1 font-medium"
                    >
                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
                        </svg>
                        Back to Library
                    </Link>

                    <div className="flex items-start gap-6 mt-6">
                        <div
                            className="w-20 h-20 rounded-2xl flex items-center justify-center text-white text-4xl flex-shrink-0 shadow-lg"
                            style={{ backgroundColor: topic.color }}
                        >
                            📘
                        </div>
                        <div className="flex-1">
                            <h1 className="text-4xl font-bold text-[#3E3832] mb-2">{topic.name}</h1>
                            {topic.description && (
                                <p className="text-[#6B6358] text-lg mb-3">{topic.description}</p>
                            )}
                            <div className="flex items-center gap-2 text-sm text-[#9B8F7E]">
                                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
                                </svg>
                                {topic.total_items} items
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            {/* Filters */}
            <div className="bg-[#FFF9ED]/50 backdrop-blur-sm border-b border-[#E5DCC8] sticky top-[88px] z-10">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                    <div className="flex gap-2 py-4 overflow-x-auto">
                        <button
                            onClick={() => setFilter('all')}
                            className={`px-5 py-2.5 rounded-xl whitespace-nowrap transition-all font-medium ${filter === 'all'
                                    ? 'bg-[#D4A574] text-white shadow-sm'
                                    : 'bg-[#FFF9ED] text-[#6B6358] hover:bg-[#F0EBE0] border-2 border-[#E5DCC8]'
                                }`}
                        >
                            All ({items.length})
                        </button>
                        <button
                            onClick={() => setFilter('message')}
                            className={`px-5 py-2.5 rounded-xl whitespace-nowrap transition-all font-medium ${filter === 'message'
                                    ? 'bg-[#D4A574] text-white shadow-sm'
                                    : 'bg-[#FFF9ED] text-[#6B6358] hover:bg-[#F0EBE0] border-2 border-[#E5DCC8]'
                                }`}
                        >
                            💬 Messages ({items.filter(i => i.item_type === 'message').length})
                        </button>
                        <button
                            onClick={() => setFilter('reflection')}
                            className={`px-5 py-2.5 rounded-xl whitespace-nowrap transition-all font-medium ${filter === 'reflection'
                                    ? 'bg-[#D4A574] text-white shadow-sm'
                                    : 'bg-[#FFF9ED] text-[#6B6358] hover:bg-[#F0EBE0] border-2 border-[#E5DCC8]'
                                }`}
                        >
                            💡 Reflections ({items.filter(i => i.item_type === 'reflection').length})
                        </button>
                        <button
                            onClick={() => setFilter('action')}
                            className={`px-5 py-2.5 rounded-xl whitespace-nowrap transition-all font-medium ${filter === 'action'
                                    ? 'bg-[#D4A574] text-white shadow-sm'
                                    : 'bg-[#FFF9ED] text-[#6B6358] hover:bg-[#F0EBE0] border-2 border-[#E5DCC8]'
                                }`}
                        >
                            ✓ Actions ({items.filter(i => i.item_type === 'action').length})
                        </button>
                        <button
                            onClick={() => setFilter('file')}
                            className={`px-5 py-2.5 rounded-xl whitespace-nowrap transition-all font-medium ${filter === 'file'
                                    ? 'bg-[#D4A574] text-white shadow-sm'
                                    : 'bg-[#FFF9ED] text-[#6B6358] hover:bg-[#F0EBE0] border-2 border-[#E5DCC8]'
                                }`}
                        >
                            📎 Files ({items.filter(i => i.item_type === 'file').length})
                        </button>
                    </div>
                </div>
            </div>

            {/* Items List */}
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
                {filteredItems.length === 0 ? (
                    <div className="text-center py-20">
                        <div className="w-20 h-20 rounded-full bg-[#E8D5B7] flex items-center justify-center mx-auto mb-4">
                            <span className="text-4xl">{getItemIcon(filter === 'all' ? 'message' : filter)}</span>
                        </div>
                        <p className="text-[#6B6358]">No {filter === 'all' ? 'items' : filter + 's'} in this topic yet</p>
                    </div>
                ) : (
                    <div className="space-y-4">
                        {filteredItems.map((item) => {
                            const cardClassName = `bg-[#FFF9ED] rounded-2xl border-2 border-[#E5DCC8] p-6 hover:shadow-lg hover:border-[#D4A574] transition-all block ${
                                item.chat_id ? 'cursor-pointer' : ''
                            }`;

                            const cardContent = (
                                <>
                                    <div className="flex items-start justify-between mb-4">
                                        <div className="flex items-center gap-3">
                                            <span className="text-3xl">{getItemIcon(item.item_type)}</span>
                                            <div>
                                                <span className="text-xs font-semibold text-[#9B8F7E] uppercase tracking-wide">
                                                    {getItemTypeLabel(item.item_type)}
                                                </span>
                                                {item.source === 'ai' && item.confidence_score && (
                                                    <div className="flex items-center gap-1 mt-1">
                                                        <span className="text-xs px-2 py-0.5 bg-[#E8D5B7] text-[#8B7355] rounded-full font-medium">
                                                            AI-tagged {Math.round(item.confidence_score * 100)}%
                                                        </span>
                                                    </div>
                                                )}
                                            </div>
                                        </div>
                                        <div className="flex items-center gap-2">
                                            {item.chat_id && (
                                                <span className="text-xs px-2 py-1 bg-[#F0EBE0] text-[#D4A574] rounded-md font-medium flex items-center gap-1">
                                                    <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7l5 5m0 0l-5 5m5-5H6" />
                                                    </svg>
                                                    Go to chat
                                                </span>
                                            )}
                                            <span className="text-xs text-[#9B8F7E] flex items-center gap-1">
                                                <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
                                                </svg>
                                                {new Date(item.created_at).toLocaleDateString()}
                                            </span>
                                        </div>
                                    </div>

                                    {item.title && (
                                        <h3 className="font-semibold text-[#3E3832] mb-3 text-lg">{item.title}</h3>
                                    )}

                                    {item.content && (
                                        <p className="text-[#6B6358] whitespace-pre-wrap leading-relaxed">{item.content}</p>
                                    )}
                                </>
                            );

                            return item.chat_id ? (
                                <Link
                                    key={item.id}
                                    href={`/chat?id=${item.chat_id}`}
                                    className={cardClassName}
                                >
                                    {cardContent}
                                </Link>
                            ) : (
                                <div key={item.id} className={cardClassName}>
                                    {cardContent}
                                </div>
                            );
                        })}
                    </div>
                )}
            </div>
        </div>
    );
}
