import React, { useState, useEffect, useRef } from 'react';
import { Send, Sparkles, Bot, User, RefreshCw, Flame, ChevronRight, ExternalLink } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { agent } from '../lib/agent';
import ProductCard from './ProductCard';
import ProductModal from './ProductModal';

// Theme configuration
const theme = {
    primaryColor: '#E53935',
    backgroundColor: '#FFFFFF',
    chatBackgroundColor: '#F7F7F7',
    borderRadius: 16,
};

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

// Option Card Component for category/option selection
const OptionCard = ({ option, isSelected, onSelect, image }) => (
    <motion.button
        whileHover={{ scale: 1.02 }}
        whileTap={{ scale: 0.98 }}
        onClick={() => onSelect(option)}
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
        {option.badge && <Badge label={option.badge} icon="flame" />}

        {/* Image Placeholder */}
        <div className="w-16 h-16 rounded-lg bg-gray-100 flex items-center justify-center mb-2 mt-2 overflow-hidden">
            {image ? (
                <img src={image} alt={option.label} className="w-full h-full object-cover rounded-lg" />
            ) : (
                <div className="w-12 h-12 rounded-md bg-gray-200 flex items-center justify-center">
                    <svg className="w-6 h-6 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
                    </svg>
                </div>
            )}
        </div>

        <span className="text-sm font-medium text-gray-800 text-center">{option.label}</span>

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

// Bot Message Component with optional card options
const BotMessage = ({ text, options, selectedOption, onOptionSelect, showCards = false }) => (
    <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex flex-col gap-3"
    >
        <div className="flex items-start gap-2">
            {/* Bot Avatar */}
            <div
                className="w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0"
                style={{ backgroundColor: theme.primaryColor }}
            >
                <Bot size={16} className="text-white" />
            </div>

            {/* Message Bubble */}
            <div className="max-w-[85%] px-4 py-3 rounded-2xl rounded-tl-md bg-gray-100 text-gray-800 text-sm leading-relaxed">
                {text}
            </div>
        </div>

        {/* Card Options */}
        {showCards && options && options.length > 0 && (
            <div className="overflow-x-auto pb-2 -mx-4 px-4 scrollbar-hide ml-10">
                <div className="flex gap-3 min-w-max py-2">
                    {options.map((option, idx) => (
                        <OptionCard
                            key={option.id || idx}
                            option={option}
                            isSelected={selectedOption === option.id || selectedOption === option.label}
                            onSelect={() => onOptionSelect(option)}
                            image={option.image}
                        />
                    ))}
                </div>
            </div>
        )}
    </motion.div>
);

// User Reply Component
const UserReply = ({ text }) => (
    <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex justify-end"
    >
        <div className="flex items-start gap-2 flex-row-reverse">
            <div className="w-8 h-8 rounded-full bg-gray-600 flex items-center justify-center flex-shrink-0">
                <User size={16} className="text-white" />
            </div>
            <div
                className="max-w-[85%] px-4 py-3 rounded-2xl rounded-tr-md text-white text-sm"
                style={{ backgroundColor: theme.primaryColor }}
            >
                {text}
            </div>
        </div>
    </motion.div>
);

// Main Chat Interface Component
const ChatInterface = () => {
    const [messages, setMessages] = useState([]);
    const [inputValue, setInputValue] = useState('');
    const [isTyping, setIsTyping] = useState(false);
    const [categories, setCategories] = useState([]);
    const [selectedCategory, setSelectedCategory] = useState(null);
    const [showCategoryCards, setShowCategoryCards] = useState(true);
    const messagesEndRef = useRef(null);

    // Fetch categories from backend/products on mount
    useEffect(() => {
        const initChat = async () => {
            try {
                await agent.reset();
                console.log("Session reset on mount");

                // Fetch categories dynamically
                const cats = await agent.getCategories();
                setCategories(cats);

                // Initial greeting
                const greeting = {
                    id: 'init',
                    text: "Merhaba! Size en uygun ürünleri bulmak için buradayım. Önce hangi kategoride ürün aradığınızı seçer misiniz?",
                    sender: 'agent',
                    timestamp: new Date(),
                    options: cats, // Pass fetched categories as options
                    showCategoryCards: true,
                };
                setMessages([greeting]);
            } catch (error) {
                console.error("Failed to reset session:", error);
            }
        };

        initChat();
    }, []);

    useEffect(() => {
        scrollToBottom();
    }, [messages, isTyping]);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

    const handleReset = async () => {
        try {
            await agent.reset();
            setSelectedCategory(null);
            setShowCategoryCards(true);

            // Fetch categories again for reset
            const cats = await agent.getCategories();
            setCategories(cats);

            const greeting = {
                id: 'init-' + Date.now(),
                text: "Merhaba! Size en uygun ürünleri bulmak için buradayım. Önce hangi kategoride ürün aradığınızı seçer misiniz?",
                sender: 'agent',
                timestamp: new Date(),
                options: cats, // Pass fetched categories as options
                showCategoryCards: true,
            };
            setMessages([greeting]);
            setInputValue('');
        } catch (error) {
            console.error("Reset failed:", error);
        }
    };

    const handleOptionSelect = async (option) => {
        // If it's a category selection or any other flow step
        const selectionText = option.label || option.value || option.id;

        // Add user message
        const userMessage = {
            id: Date.now().toString(),
            text: selectionText,
            sender: 'user',
            timestamp: new Date(),
        };
        setMessages(prev => [...prev, userMessage]);
        setIsTyping(true);

        try {
            // Send selection to backend
            // For flow, we send the value
            const response = await agent.processMessage(option.value || option.id || option.label);
            setMessages(prev => [...prev, response]);
        } catch (error) {
            console.error("Error processing selection:", error);
        } finally {
            setIsTyping(false);
        }
    };

    const handleSendMessage = async (e) => {
        e.preventDefault();
        if (!inputValue.trim()) return;

        const userMessage = {
            id: Date.now().toString(),
            text: inputValue,
            sender: 'user',
            timestamp: new Date(),
        };

        setMessages(prev => [...prev, userMessage]);
        setInputValue('');
        setIsTyping(true);

        try {
            const response = await agent.processMessage(userMessage.text);
            setMessages(prev => [...prev, response]);
        } catch (error) {
            console.error("Error processing message:", error);
        } finally {
            setIsTyping(false);
        }
    };

    return (
        <div className="flex flex-col h-screen w-full bg-white">
            {/* Header */}
            <header
                className="border-b border-gray-200 p-4 flex items-center justify-between gap-3 sticky top-0 z-10"
                style={{ backgroundColor: theme.backgroundColor }}
            >
                <div className="flex items-center gap-3">
                    <div
                        className="w-10 h-10 rounded-full flex items-center justify-center shadow-lg"
                        style={{ backgroundColor: theme.primaryColor }}
                    >
                        <Bot className="text-white w-6 h-6" />
                    </div>
                    <div>
                        <h1 className="text-gray-900 font-bold text-lg">Asistan</h1>
                        <div className="flex items-center gap-1.5">
                            <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse"></span>
                            <span className="text-gray-500 text-xs">Çevrimiçi</span>
                        </div>
                    </div>
                </div>

                <button
                    onClick={handleReset}
                    className="p-2 hover:bg-gray-100 rounded-lg text-gray-500 hover:text-gray-800 transition-colors flex items-center gap-2 text-sm"
                    title="Sohbeti Sıfırla"
                >
                    <RefreshCw size={18} />
                    <span className="hidden sm:inline">Yeni Sohbet</span>
                </button>
            </header>

            {/* Messages Area */}
            <div
                className="flex-1 overflow-y-auto p-4 space-y-4"
                style={{ backgroundColor: theme.chatBackgroundColor }}
            >
                <AnimatePresence initial={false}>
                    {messages.map((msg) => (
                        <div key={msg.id}>
                            {msg.sender === 'user' ? (
                                <UserReply text={msg.text} />
                            ) : (
                                <>
                                    <BotMessage
                                        text={msg.text}
                                        options={msg.options || []}
                                        selectedOption={null}
                                        onOptionSelect={handleOptionSelect}
                                        showCards={msg.options && msg.options.length > 0}
                                    />

                                    {/* Product Recommendations */}
                                    {msg.products && msg.products.length > 0 && (
                                        <motion.div
                                            initial={{ opacity: 0, y: 10 }}
                                            animate={{ opacity: 1, y: 0 }}
                                            className="ml-10 mt-3"
                                        >
                                            <div className="overflow-x-auto pb-2 -mx-4 px-4 scrollbar-hide">
                                                <div className="flex gap-3 min-w-max">
                                                    {msg.products.map(product => (
                                                        <div key={product.id} className="w-48 flex-shrink-0">
                                                            <ProductCardMini product={product} />
                                                        </div>
                                                    ))}
                                                </div>
                                            </div>
                                        </motion.div>
                                    )}
                                </>
                            )}
                        </div>
                    ))}
                </AnimatePresence>

                {isTyping && (
                    <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        className="flex gap-2 items-start"
                    >
                        <div
                            className="w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0"
                            style={{ backgroundColor: theme.primaryColor }}
                        >
                            <Bot size={16} className="text-white" />
                        </div>
                        <div className="bg-gray-100 px-4 py-3 rounded-2xl rounded-tl-md flex items-center gap-1">
                            <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></span>
                            <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></span>
                            <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></span>
                        </div>
                    </motion.div>
                )}
                <div ref={messagesEndRef} />
            </div>

            {/* Input Area */}
            <div className="p-4 bg-white border-t border-gray-200">
                <form onSubmit={handleSendMessage} className="relative flex items-center gap-2">
                    <input
                        type="text"
                        value={inputValue}
                        onChange={(e) => setInputValue(e.target.value)}
                        placeholder="Mesajınızı yazın..."
                        className="w-full bg-gray-100 text-gray-800 placeholder-gray-500 border border-gray-200 rounded-xl py-3.5 pl-4 pr-12 focus:outline-none focus:border-red-400 focus:bg-white transition-all"
                    />
                    <button
                        type="submit"
                        disabled={!inputValue.trim() || isTyping}
                        className="absolute right-2 p-2 text-white rounded-lg disabled:opacity-50 transition-colors"
                        style={{ backgroundColor: theme.primaryColor }}
                    >
                        <Send size={18} />
                    </button>
                </form>
            </div>
        </div>
    );
};

// Mini Product Card for horizontal scroll
const ProductCardMini = ({ product }) => {
    const [isModalOpen, setIsModalOpen] = useState(false);

    return (
        <>
            <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className="bg-white border border-gray-200 rounded-xl overflow-hidden hover:border-red-400 transition-all duration-300 group shadow-sm"
            >
                <div className="relative aspect-square overflow-hidden bg-gray-50">
                    <img
                        src={product.image_url}
                        alt={product.title}
                        className="w-full h-full object-contain p-2 group-hover:scale-105 transition-transform duration-500"
                    />
                    <div
                        className="absolute top-2 right-2 text-white text-xs font-bold px-2 py-1 rounded-full shadow-lg"
                        style={{ backgroundColor: theme.primaryColor }}
                    >
                        {product.price} TL
                    </div>
                </div>

                <div className="p-3">
                    <h3 className="text-xs font-semibold text-gray-800 leading-tight line-clamp-2 mb-2">
                        {product.title}
                    </h3>

                    <button
                        onClick={() => setIsModalOpen(true)}
                        className="w-full flex items-center justify-center gap-1.5 text-white text-xs font-medium py-2 rounded-lg transition-colors cursor-pointer"
                        style={{ backgroundColor: theme.primaryColor }}
                    >
                        <span>İncele</span>
                        <ExternalLink size={12} />
                    </button>
                </div>
            </motion.div>

            <ProductModal
                product={product}
                isOpen={isModalOpen}
                onClose={() => setIsModalOpen(false)}
            />
        </>
    );
};

export default ChatInterface;
