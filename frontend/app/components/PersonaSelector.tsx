'use client';

import { useEffect, useState } from 'react';
import api from '@/utils/api';

interface Persona {
    id: string;
    name: string;
    description: string;
    is_system: boolean;
    is_default: boolean;
}

interface PersonaSelectorProps {
    currentPersonaId?: string;
    onPersonaChange: (personaId: string) => void;
}

export default function PersonaSelector({ currentPersonaId, onPersonaChange }: PersonaSelectorProps) {
    const [personas, setPersonas] = useState<Persona[]>([]);
    const [showDropdown, setShowDropdown] = useState(false);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        loadPersonas();
    }, []);

    const loadPersonas = async () => {
        try {
            setLoading(true);
            const response = await api.get('/personas');
            const allPersonas = [
                ...response.data.system_personas,
                ...response.data.user_personas
            ];
            setPersonas(allPersonas);
        } catch (error) {
            console.error('Failed to load personas:', error);
        } finally {
            setLoading(false);
        }
    };

    const currentPersona = personas.find(p => p.id === currentPersonaId) || personas.find(p => p.is_default);

    const getPersonaIcon = (name: string) => {
        const icons: Record<string, string> = {
            'Coach': '🎯',
            'Analyst': '📊',
            'Friend': '🤝',
            'Mentor': '🧙',
            'Socratic': '🤔',
            'Furious': '😡',
        };
        return icons[name] || '🤖';
    };

    if (loading || !currentPersona) {
        return (
            <div className="flex items-center gap-2 px-3 py-1.5 bg-[#F0EBE0] rounded-lg">
                <div className="w-4 h-4 border-2 border-[#D4A574] border-t-transparent rounded-full animate-spin"></div>
                <span className="text-sm text-[#6B6358]">Loading...</span>
            </div>
        );
    }

    return (
        <div className="relative">
            <button
                onClick={() => setShowDropdown(!showDropdown)}
                className="flex items-center gap-2 px-3 py-1.5 bg-white border-2 border-[#E5DCC8] rounded-lg hover:border-[#D4A574] transition-all"
            >
                <span className="text-lg">{getPersonaIcon(currentPersona.name)}</span>
                <span className="text-sm font-medium text-[#3E3832]">{currentPersona.name}</span>
                <svg
                    className={`w-4 h-4 text-[#9B8F7E] transition-transform ${showDropdown ? 'rotate-180' : ''}`}
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                </svg>
            </button>

            {showDropdown && (
                <>
                    {/* Backdrop */}
                    <div
                        className="fixed inset-0 z-10"
                        onClick={() => setShowDropdown(false)}
                    />

                    {/* Dropdown */}
                    <div className="absolute top-full right-0 mt-2 w-80 bg-[#FFF9ED] rounded-xl shadow-lg border border-[#E5DCC8] overflow-hidden z-20">
                        <div className="p-3 border-b border-[#E5DCC8] bg-[#F5F1E8]">
                            <h3 className="text-sm font-semibold text-[#3E3832]">Select Persona</h3>
                            <p className="text-xs text-[#6B6358] mt-0.5">Choose how ThoughtMate responds</p>
                        </div>

                        <div className="max-h-96 overflow-y-auto">
                            {/* System Personas */}
                            <div className="p-2">
                                <p className="text-xs font-semibold text-[#9B8F7E] uppercase tracking-wide px-2 py-1">System Personas</p>
                                {personas.filter(p => p.is_system).map((persona) => (
                                    <button
                                        key={persona.id}
                                        onClick={() => {
                                            onPersonaChange(persona.id);
                                            setShowDropdown(false);
                                        }}
                                        className={`w-full text-left px-3 py-3 rounded-lg transition-all mb-1 ${currentPersona?.id === persona.id
                                            ? 'bg-[#F0EBE0] border-2 border-[#D4A574]'
                                            : 'hover:bg-[#F5F1E8] border-2 border-transparent'
                                            }`}
                                    >
                                        <div className="flex items-start gap-3">
                                            <span className="text-2xl">{getPersonaIcon(persona.name)}</span>
                                            <div className="flex-1 min-w-0">
                                                <div className="flex items-center gap-2">
                                                    <span className="font-medium text-[#3E3832]">{persona.name}</span>
                                                    {persona.is_default && (
                                                        <span className="text-xs px-1.5 py-0.5 bg-[#E8D5B7] text-[#8B7355] rounded font-medium">
                                                            Default
                                                        </span>
                                                    )}
                                                </div>
                                                <p className="text-xs text-[#6B6358] mt-1 line-clamp-2">{persona.description}</p>
                                            </div>
                                            {currentPersona?.id === persona.id && (
                                                <svg className="w-5 h-5 text-[#D4A574] flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                                                    <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                                                </svg>
                                            )}
                                        </div>
                                    </button>
                                ))}
                            </div>

                            {/* User Personas */}
                            {personas.filter(p => !p.is_system).length > 0 && (
                                <div className="p-2 border-t border-[#E5DCC8]">
                                    <p className="text-xs font-semibold text-[#9B8F7E] uppercase tracking-wide px-2 py-1">Your Custom Personas</p>
                                    {personas.filter(p => !p.is_system).map((persona) => (
                                        <button
                                            key={persona.id}
                                            onClick={() => {
                                                onPersonaChange(persona.id);
                                                setShowDropdown(false);
                                            }}
                                            className={`w-full text-left px-3 py-3 rounded-lg transition-all mb-1 ${currentPersona?.id === persona.id
                                                ? 'bg-[#F0EBE0] border-2 border-[#D4A574]'
                                                : 'hover:bg-[#F5F1E8] border-2 border-transparent'
                                                }`}
                                        >
                                            <div className="flex items-start gap-3">
                                                <span className="text-2xl">✨</span>
                                                <div className="flex-1 min-w-0">
                                                    <span className="font-medium text-[#3E3832]">{persona.name}</span>
                                                    <p className="text-xs text-[#6B6358] mt-1 line-clamp-2">{persona.description}</p>
                                                </div>
                                                {currentPersona?.id === persona.id && (
                                                    <svg className="w-5 h-5 text-[#D4A574] flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                                                        <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                                                    </svg>
                                                )}
                                            </div>
                                        </button>
                                    ))}
                                </div>
                            )}
                        </div>
                    </div>
                </>
            )}
        </div>
    );
}
