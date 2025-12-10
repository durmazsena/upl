import React, { useState } from 'react';
import { X, Flame, ChevronRight } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

// Theme configuration
const theme = {
    primaryColor: '#E53935',
    backgroundColor: '#FFFFFF',
    chatBackgroundColor: '#F7F7F7',
    borderRadius: 16,
};

// Sample configurator data
const configuratorSteps = [
    {
        id: 'sink_type',
        type: 'question',
        botMessage: 'İlk olarak lavabodan başlayalım. Nasıl bir lavabo tipi istersiniz?',
        inputMode: 'card-select',
        optionCards: [
            {
                id: 'countertop',
                label: 'Tezgah Üstü',
                badge: { label: 'En Popüler', variant: 'primary', icon: 'flame' },
                image: 'sink_countertop.jpg',
            },
            {
                id: 'undermount',
                label: 'Gömme',
                image: 'sink_undermount.jpg',
            },
            {
                id: 'wall_hung',
                label: 'Asma',
                image: 'sink_wall_hung.jpg',
            },
        ],
    },
    {
        id: 'price_segment',
        type: 'question',
        botMessage: 'Tezgah üstü lavabo seçtiniz. Harika görünüyor! Şimdi bu lavabo için bütçenize uygun bir seçenek belirleyelim.',
        inputMode: 'card-select',
        optionCards: [
            {
                id: 'economy',
                label: 'Ekonomik',
                image: 'budget_economy.jpg',
            },
            {
                id: 'standard',
                label: 'Standart',
                badge: { label: 'En Popüler', variant: 'primary', icon: 'flame' },
                image: 'budget_standard.jpg',
            },
            {
                id: 'luxury',
                label: 'Lüks',
                image: 'budget_luxury.jpg',
            },
        ],
    },
];

// Badge Component
const Badge = ({ label, icon }) => (
    <div
        className="absolute -top-2 left-1/2 -translate-x-1/2 flex items-center gap-1 px-2 py-0.5 rounded-full text-white text-xs font-medium whitespace-nowrap z-10"
        style={{ backgroundColor: theme.primaryColor }}
    >
        {icon === 'flame' && <Flame size={12} />}
        <span>{label}</span>
    </div>
);

// Option Card Component
const OptionCard = ({ card, isSelected, onSelect }) => (
    <motion.button
        whileHover={{ scale: 1.02 }}
        whileTap={{ scale: 0.98 }}
        onClick={() => onSelect(card.id)}
        className="relative flex-shrink-0 w-28 flex flex-col items-center p-3 rounded-xl bg-white transition-all duration-200"
        style={{
            border: isSelected
                ? `2px solid ${theme.primaryColor}`
                : '2px solid #E5E7EB',
            boxShadow: isSelected
                ? `0 4px 12px ${theme.primaryColor}30`
                : '0 2px 8px rgba(0,0,0,0.06)',
        }}
    >
        {card.badge && <Badge label={card.badge.label} icon={card.badge.icon} />}

        {/* Image Placeholder */}
        <div className="w-16 h-16 rounded-lg bg-gray-100 flex items-center justify-center mb-2 mt-2 overflow-hidden">
            <div className="w-12 h-12 rounded-md bg-gray-200 flex items-center justify-center">
                <svg className="w-6 h-6 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
                </svg>
            </div>
        </div>

        <span className="text-sm font-medium text-gray-800 text-center">{card.label}</span>

        {/* Selection Indicator */}
        {isSelected && (
            <motion.div
                initial={{ scale: 0 }}
                animate={{ scale: 1 }}
                className="absolute -bottom-1 -right-1 w-5 h-5 rounded-full flex items-center justify-center"
                style={{ backgroundColor: theme.primaryColor }}
            >
                <svg className="w-3 h-3 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
                </svg>
            </motion.div>
        )}
    </motion.button>
);

// Bot Message Component
const BotMessage = ({ text }) => (
    <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex items-start gap-2 mb-4"
    >
        {/* Bot Avatar */}
        <div
            className="w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0"
            style={{ backgroundColor: theme.primaryColor }}
        >
            <svg className="w-4 h-4 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" />
            </svg>
        </div>

        {/* Message Bubble */}
        <div className="max-w-[80%] px-4 py-3 rounded-2xl rounded-tl-md bg-gray-100 text-gray-800 text-sm leading-relaxed">
            {text}
        </div>
    </motion.div>
);

// User Reply Component
const UserReply = ({ text }) => (
    <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex justify-end mb-4"
    >
        <div
            className="max-w-[80%] px-4 py-3 rounded-2xl rounded-tr-md text-white text-sm"
            style={{ backgroundColor: theme.primaryColor }}
        >
            {text}
        </div>
    </motion.div>
);

// Main Component
const AiConfiguratorChat = ({ isOpen = true, onClose }) => {
    const [currentStepIndex, setCurrentStepIndex] = useState(0);
    const [selections, setSelections] = useState({});
    const [completedSteps, setCompletedSteps] = useState([]);

    const currentStep = configuratorSteps[currentStepIndex];

    const handleCardSelect = (stepId, cardId) => {
        setSelections(prev => ({ ...prev, [stepId]: cardId }));
    };

    const handleNext = () => {
        if (!selections[currentStep.id]) return;

        // Add current step to completed
        const selectedCard = currentStep.optionCards.find(c => c.id === selections[currentStep.id]);
        setCompletedSteps(prev => [...prev, {
            ...currentStep,
            selectedLabel: selectedCard?.label || '',
        }]);

        if (currentStepIndex < configuratorSteps.length - 1) {
            setCurrentStepIndex(prev => prev + 1);
        }
    };

    if (!isOpen) return null;

    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 20 }}
            className="fixed bottom-4 left-4 w-[360px] max-w-[calc(100vw-2rem)] max-h-[600px] flex flex-col bg-white shadow-2xl overflow-hidden z-50"
            style={{ borderRadius: theme.borderRadius }}
        >
            {/* Header */}
            <div
                className="flex items-center justify-between px-4 py-3 border-b border-gray-100"
                style={{ backgroundColor: theme.backgroundColor }}
            >
                <h2 className="text-lg font-semibold text-gray-900">AI Konfigüratör</h2>
                <button
                    onClick={onClose}
                    className="p-1.5 rounded-full hover:bg-gray-100 transition-colors"
                >
                    <X size={20} className="text-gray-500" />
                </button>
            </div>

            {/* Chat Area */}
            <div
                className="flex-1 overflow-y-auto p-4"
                style={{ backgroundColor: theme.chatBackgroundColor }}
            >
                <AnimatePresence mode="wait">
                    {/* Completed Steps */}
                    {completedSteps.map((step, idx) => (
                        <div key={step.id + '-completed'}>
                            <BotMessage text={step.botMessage} />
                            <UserReply text={step.selectedLabel} />
                        </div>
                    ))}

                    {/* Current Step */}
                    {currentStep && (
                        <motion.div
                            key={currentStep.id}
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                        >
                            <BotMessage text={currentStep.botMessage} />

                            {/* Card Options - Horizontal Scroll */}
                            <div className="overflow-x-auto pb-4 -mx-4 px-4 scrollbar-hide">
                                <div className="flex gap-3 min-w-max py-2">
                                    {currentStep.optionCards.map(card => (
                                        <OptionCard
                                            key={card.id}
                                            card={card}
                                            isSelected={selections[currentStep.id] === card.id}
                                            onSelect={(cardId) => handleCardSelect(currentStep.id, cardId)}
                                        />
                                    ))}
                                </div>
                            </div>
                        </motion.div>
                    )}
                </AnimatePresence>
            </div>

            {/* Footer */}
            <div className="p-4 border-t border-gray-100 bg-white">
                <motion.button
                    whileHover={{ scale: 1.01 }}
                    whileTap={{ scale: 0.99 }}
                    onClick={handleNext}
                    disabled={!selections[currentStep?.id]}
                    className="w-full py-3.5 rounded-xl text-white font-semibold text-base flex items-center justify-center gap-2 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
                    style={{
                        backgroundColor: theme.primaryColor,
                        boxShadow: `0 4px 14px ${theme.primaryColor}40`
                    }}
                >
                    <span>İlerle</span>
                    <ChevronRight size={20} />
                </motion.button>
            </div>
        </motion.div>
    );
};

export default AiConfiguratorChat;
