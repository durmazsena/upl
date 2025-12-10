import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { ExternalLink } from 'lucide-react';
import ProductModal from './ProductModal';

const ProductCard = ({ product }) => {
    const [isModalOpen, setIsModalOpen] = useState(false);

    return (
        <>
            <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                className="bg-white/10 backdrop-blur-md border border-white/20 rounded-xl overflow-hidden hover:border-purple-500/50 transition-all duration-300 group"
            >
                <div className="relative aspect-square overflow-hidden bg-white">
                    <img
                        src={product.image_url}
                        alt={product.title}
                        className="w-full h-full object-contain p-4 group-hover:scale-105 transition-transform duration-500"
                    />
                    <div className="absolute top-2 right-2 bg-purple-600 text-white text-xs font-bold px-2 py-1 rounded-full shadow-lg">
                        {product.price} TL
                    </div>
                </div>

                <div className="p-4">
                    <div className="flex items-start justify-between gap-2 mb-2">
                        <h3 className="text-sm font-semibold text-white leading-tight line-clamp-2">
                            {product.title}
                        </h3>
                    </div>

                    <div className="flex flex-wrap gap-1 mb-3">
                        {product.attributes?.brand && (
                            <span className="text-[10px] px-1.5 py-0.5 bg-white/5 rounded text-gray-300 border border-white/10">
                                {product.attributes.brand}
                            </span>
                        )}
                        {product.attributes?.color && (
                            <span className="text-[10px] px-1.5 py-0.5 bg-white/5 rounded text-gray-300 border border-white/10">
                                {product.attributes.color}
                            </span>
                        )}
                    </div>

                    <button
                        onClick={() => setIsModalOpen(true)}
                        className="w-full flex items-center justify-center gap-2 bg-purple-600 hover:bg-purple-700 text-white text-xs font-medium py-2 rounded-lg transition-colors cursor-pointer"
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

export default ProductCard;
