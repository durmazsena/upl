import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { X } from 'lucide-react';

const ProductModal = ({ product, isOpen, onClose }) => {
    if (!product) return null;

    return (
        <AnimatePresence>
            {isOpen && (
                <>
                    {/* Backdrop */}
                    <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        onClick={onClose}
                        className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4"
                    >
                        {/* Modal Card */}
                        <motion.div
                            initial={{ opacity: 0, scale: 0.9, y: 20 }}
                            animate={{ opacity: 1, scale: 1, y: 0 }}
                            exit={{ opacity: 0, scale: 0.9, y: 20 }}
                            onClick={(e) => e.stopPropagation()}
                            className="bg-slate-800 border border-white/20 rounded-2xl max-w-2xl w-full max-h-[90vh] overflow-y-auto shadow-2xl"
                        >
                            {/* Close Button */}
                            <button
                                onClick={onClose}
                                className="absolute top-4 right-4 z-10 bg-slate-700/80 hover:bg-slate-600 text-white p-2 rounded-full transition-colors"
                            >
                                <X size={20} />
                            </button>

                            {/* Product Image */}
                            <div className="relative w-full aspect-square bg-white overflow-hidden">
                                <img
                                    src={product.image_url}
                                    alt={product.title}
                                    className="w-full h-full object-contain p-8"
                                />
                            </div>

                            {/* Product Info */}
                            <div className="p-6 space-y-4">
                                {/* Title and Price */}
                                <div className="flex items-start justify-between gap-4">
                                    <h2 className="text-2xl font-bold text-white leading-tight">
                                        {product.title}
                                    </h2>
                                    <div className="bg-purple-600 text-white text-xl font-bold px-4 py-2 rounded-lg shadow-lg whitespace-nowrap">
                                        {product.price} TL
                                    </div>
                                </div>

                                {/* Description */}
                                {product.description && (
                                    <div className="bg-slate-700/50 rounded-lg p-4">
                                        <h3 className="text-sm font-semibold text-gray-300 mb-2">Açıklama</h3>
                                        <p className="text-sm text-gray-200 leading-relaxed">
                                            {product.description}
                                        </p>
                                    </div>
                                )}

                                {/* Attributes */}
                                {product.attributes && Object.keys(product.attributes).length > 0 && (
                                    <div className="bg-slate-700/50 rounded-lg p-4">
                                        <h3 className="text-sm font-semibold text-gray-300 mb-3">Özellikler</h3>
                                        <div className="grid grid-cols-2 gap-3">
                                            {Object.entries(product.attributes).map(([key, value]) => (
                                                <div key={key} className="flex flex-col">
                                                    <span className="text-xs text-gray-400 uppercase tracking-wide mb-1">
                                                        {key}
                                                    </span>
                                                    <span className="text-sm text-white font-medium">
                                                        {typeof value === 'boolean' ? (value ? 'Evet' : 'Hayır') : String(value)}
                                                    </span>
                                                </div>
                                            ))}
                                        </div>
                                    </div>
                                )}

                                {/* Action Buttons */}
                                <div className="flex gap-3 pt-4">
                                    {product.url && (
                                        <a
                                            href={product.url}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            className="flex-1 bg-purple-600 hover:bg-purple-700 text-white text-center font-medium py-3 px-4 rounded-lg transition-colors"
                                        >
                                            Ürün Sayfasına Git
                                        </a>
                                    )}
                                    <button
                                        onClick={onClose}
                                        className="flex-1 bg-slate-600 hover:bg-slate-500 text-white font-medium py-3 px-4 rounded-lg transition-colors"
                                    >
                                        Kapat
                                    </button>
                                </div>
                            </div>
                        </motion.div>
                    </motion.div>
                </>
            )}
        </AnimatePresence>
    );
};

export default ProductModal;

