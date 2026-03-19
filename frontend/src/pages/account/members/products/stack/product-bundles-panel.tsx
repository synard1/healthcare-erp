import { useState, useEffect } from 'react';
import {
  Package,
  Plus,
  Trash2,
  X,
  Check,
  Layers,
  Percent,
  Box,
  AlertCircle,
  Sparkles,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';
import {
  bundlesApi,
  productsApi,
  type ProductBundleResponse,
  type ProductResponse,
} from '@/api/users';

export default function ProductBundlesPanel() {
  const [bundles, setBundles] = useState<ProductBundleResponse[]>([]);
  const [products, setProducts] = useState<ProductResponse[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [expandedBundle, setExpandedBundle] = useState<string | null>(null);
  const [showCreateForm, setShowCreateForm] = useState(false);

  // Create form state
  const [formData, setFormData] = useState({
    name: '',
    label: '',
    description: '',
    icon: 'Package',
    discount_percent: 0,
    product_ids: [] as string[],
  });

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setIsLoading(true);
    try {
      const [bundlesData, productsData] = await Promise.all([
        bundlesApi.list(),
        productsApi.list(),
      ]);
      setBundles(bundlesData);
      setProducts(productsData);
    } catch (err) {
      console.error('Failed to load bundles:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const handleCreate = async () => {
    try {
      await bundlesApi.create({
        name: formData.name.toLowerCase().replace(/\s+/g, '_'),
        label: formData.label,
        description: formData.description || undefined,
        icon: formData.icon || undefined,
        discount_percent: formData.discount_percent,
        product_ids: formData.product_ids,
      });
      setShowCreateForm(false);
      resetForm();
      loadData();
    } catch (err) {
      console.error('Failed to create bundle:', err);
    }
  };

  const handleDelete = async (bundleId: string) => {
    if (!confirm('Delete this bundle? This action cannot be undone.')) return;
    try {
      await bundlesApi.delete(bundleId);
      loadData();
    } catch (err) {
      console.error('Failed to delete bundle:', err);
    }
  };

  const handleAddProduct = async (bundleId: string, productId: string) => {
    try {
      await bundlesApi.addProduct(bundleId, productId);
      loadData();
    } catch (err) {
      console.error('Failed to add product:', err);
    }
  };

  const handleRemoveProduct = async (bundleId: string, productId: string) => {
    try {
      await bundlesApi.removeProduct(bundleId, productId);
      loadData();
    } catch (err) {
      console.error('Failed to remove product:', err);
    }
  };

  const resetForm = () => {
    setFormData({
      name: '',
      label: '',
      description: '',
      icon: 'Package',
      discount_percent: 0,
      product_ids: [],
    });
  };

  const toggleProduct = (productId: string) => {
    setFormData((prev) => ({
      ...prev,
      product_ids: prev.product_ids.includes(productId)
        ? prev.product_ids.filter((id) => id !== productId)
        : [...prev.product_ids, productId],
    }));
  };

  const getProductsNotInBundle = (bundle: ProductBundleResponse): ProductResponse[] => {
    const bundleProductIds = bundle.items.map((item) => item.product_id);
    return products.filter((p) => !bundleProductIds.includes(p.id));
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-20">
        <div className="animate-spin rounded-full h-8 w-8 border-2 border-purple-500 border-t-transparent" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-lg font-semibold text-white flex items-center gap-2">
            <Package size={20} className="text-indigo-400" />
            Product Bundles
          </h3>
          <p className="text-sm text-gray-400 mt-1">
            Create suite packages by bundling multiple products with a discount
          </p>
        </div>
        <button
          onClick={() => {
            resetForm();
            setShowCreateForm(true);
          }}
          className="flex items-center gap-2 px-4 py-2 rounded-lg bg-gradient-to-r from-indigo-500 to-purple-500 text-white text-sm font-medium hover:from-indigo-600 hover:to-purple-600 transition-all shadow-lg shadow-indigo-500/20"
        >
          <Plus size={16} />
          New Bundle
        </button>
      </div>

      {/* Create Form */}
      {showCreateForm && (
        <div className="rounded-xl border border-indigo-500/30 bg-indigo-500/5 p-5 space-y-4 animate-in slide-in-from-top-2">
          <div className="flex items-center justify-between">
            <h4 className="font-semibold text-white flex items-center gap-2">
              <Sparkles size={16} className="text-indigo-400" />
              Create New Bundle
            </h4>
            <button onClick={() => setShowCreateForm(false)} className="text-gray-400 hover:text-white">
              <X size={18} />
            </button>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-gray-400 mb-1">Bundle Label</label>
              <input
                type="text"
                value={formData.label}
                onChange={(e) => setFormData({ ...formData, label: e.target.value, name: e.target.value.toLowerCase().replace(/\s+/g, '_') })}
                placeholder="e.g. Hospital Suite"
                className="w-full px-3 py-2 rounded-lg bg-gray-800 border border-gray-700 text-white text-sm focus:border-indigo-500 focus:outline-none transition-colors"
              />
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Discount %</label>
              <input
                type="number"
                value={formData.discount_percent}
                onChange={(e) => setFormData({ ...formData, discount_percent: parseFloat(e.target.value) || 0 })}
                min="0"
                max="100"
                className="w-full px-3 py-2 rounded-lg bg-gray-800 border border-gray-700 text-white text-sm focus:border-indigo-500 focus:outline-none transition-colors"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs text-gray-400 mb-1">Description</label>
            <textarea
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              placeholder="Comprehensive hospital management suite..."
              rows={2}
              className="w-full px-3 py-2 rounded-lg bg-gray-800 border border-gray-700 text-white text-sm focus:border-indigo-500 focus:outline-none transition-colors resize-none"
            />
          </div>

          {/* Product Selector */}
          <div>
            <label className="block text-xs text-gray-400 mb-2">Include Products</label>
            <div className="grid grid-cols-3 gap-2">
              {products.map((product) => {
                const isSelected = formData.product_ids.includes(product.id);
                return (
                  <button
                    key={product.id}
                    onClick={() => toggleProduct(product.id)}
                    className={`flex items-center gap-2 px-3 py-2 rounded-lg border text-left text-sm transition-all ${
                      isSelected
                        ? 'bg-indigo-500/20 border-indigo-500/50 text-indigo-300'
                        : 'bg-gray-800/50 border-gray-700/50 text-gray-400 hover:border-gray-600'
                    }`}
                  >
                    {isSelected ? (
                      <Check size={14} className="text-indigo-400 shrink-0" />
                    ) : (
                      <Box size={14} className="text-gray-500 shrink-0" />
                    )}
                    <span className="truncate">{product.name}</span>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="flex items-center justify-end gap-2 pt-2">
            <button
              onClick={() => setShowCreateForm(false)}
              className="px-4 py-2 rounded-lg bg-gray-700 text-gray-300 text-sm hover:bg-gray-600 transition-all"
            >
              Cancel
            </button>
            <button
              onClick={handleCreate}
              disabled={!formData.label}
              className="px-4 py-2 rounded-lg bg-gradient-to-r from-indigo-500 to-purple-500 text-white text-sm font-medium hover:from-indigo-600 hover:to-purple-600 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Create Bundle
            </button>
          </div>
        </div>
      )}

      {/* Bundles List */}
      <div className="space-y-3">
        {bundles.map((bundle) => {
          const isExpanded = expandedBundle === bundle.id;
          const availableProducts = getProductsNotInBundle(bundle);

          return (
            <div
              key={bundle.id}
              className="rounded-xl border border-gray-700/50 bg-gray-800/30 overflow-hidden transition-all hover:border-gray-600/50"
            >
              {/* Bundle Header */}
              <div
                className="flex items-center justify-between px-5 py-4 cursor-pointer"
                onClick={() => setExpandedBundle(isExpanded ? null : bundle.id)}
              >
                <div className="flex items-center gap-4">
                  <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-lg shadow-indigo-500/20">
                    <Package size={22} className="text-white" />
                  </div>
                  <div>
                    <h4 className="font-semibold text-white">{bundle.label}</h4>
                    <div className="flex items-center gap-3 mt-0.5">
                      <span className="text-xs text-gray-400 flex items-center gap-1">
                        <Layers size={11} />
                        {bundle.items.length} products
                      </span>
                      {bundle.discount_percent > 0 && (
                        <span className="text-xs font-semibold text-emerald-400 flex items-center gap-1 bg-emerald-500/10 px-2 py-0.5 rounded-full">
                          <Percent size={10} />
                          {bundle.discount_percent}% off
                        </span>
                      )}
                      <span
                        className={`text-xs px-2 py-0.5 rounded-full ${
                          bundle.is_active
                            ? 'bg-emerald-500/10 text-emerald-400'
                            : 'bg-red-500/10 text-red-400'
                        }`}
                      >
                        {bundle.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </div>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      handleDelete(bundle.id);
                    }}
                    className="p-2 rounded-lg text-gray-500 hover:text-red-400 hover:bg-red-500/10 transition-all"
                    title="Delete bundle"
                  >
                    <Trash2 size={16} />
                  </button>
                  {isExpanded ? (
                    <ChevronUp size={18} className="text-gray-400" />
                  ) : (
                    <ChevronDown size={18} className="text-gray-400" />
                  )}
                </div>
              </div>

              {/* Expanded Content */}
              {isExpanded && (
                <div className="border-t border-gray-700/30 px-5 py-4 space-y-4 animate-in slide-in-from-top-2">
                  {bundle.description && (
                    <p className="text-sm text-gray-400">{bundle.description}</p>
                  )}

                  {/* Included Products */}
                  <div>
                    <p className="text-xs font-semibold text-gray-300 mb-2">Included Products</p>
                    {bundle.items.length > 0 ? (
                      <div className="space-y-2">
                        {bundle.items.map((item) => (
                          <div
                            key={item.id}
                            className="flex items-center justify-between px-3 py-2.5 rounded-lg bg-gray-700/20 border border-gray-700/30"
                          >
                            <div className="flex items-center gap-3">
                              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-blue-500/20 to-indigo-500/20 border border-blue-500/20 flex items-center justify-center">
                                <Box size={14} className="text-blue-400" />
                              </div>
                              <div>
                                <p className="text-sm font-medium text-white">
                                  {item.product?.name || 'Unknown Product'}
                                </p>
                                {item.included_plan && (
                                  <span className="text-xs text-gray-500">
                                    Default Plan: {item.included_plan.name}
                                  </span>
                                )}
                              </div>
                            </div>
                            <button
                              onClick={() => handleRemoveProduct(bundle.id, item.product_id)}
                              className="p-1.5 rounded-md text-gray-500 hover:text-red-400 hover:bg-red-500/10 transition-all"
                              title="Remove from bundle"
                            >
                              <X size={14} />
                            </button>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <div className="text-center py-4 text-gray-500 text-xs">
                        <AlertCircle size={16} className="mx-auto mb-1 opacity-50" />
                        No products in this bundle yet
                      </div>
                    )}
                  </div>

                  {/* Add Product */}
                  {availableProducts.length > 0 && (
                    <div>
                      <p className="text-xs font-semibold text-gray-300 mb-2">Add Product</p>
                      <div className="flex flex-wrap gap-2">
                        {availableProducts.map((product) => (
                          <button
                            key={product.id}
                            onClick={() => handleAddProduct(bundle.id, product.id)}
                            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-gray-700/30 border border-gray-700/50 text-gray-400 text-xs hover:border-indigo-500/50 hover:text-indigo-300 hover:bg-indigo-500/10 transition-all"
                          >
                            <Plus size={12} />
                            {product.name}
                          </button>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Empty State */}
      {bundles.length === 0 && !showCreateForm && (
        <div className="text-center py-16">
          <Package size={56} className="mx-auto mb-4 text-gray-700" />
          <h4 className="text-lg font-semibold text-gray-400 mb-1">No Bundles Yet</h4>
          <p className="text-sm text-gray-500 mb-6">
            Create product bundles (suites) to offer discounted multi-product packages
          </p>
          <button
            onClick={() => {
              resetForm();
              setShowCreateForm(true);
            }}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-gradient-to-r from-indigo-500 to-purple-500 text-white text-sm font-medium hover:from-indigo-600 hover:to-purple-600 transition-all shadow-lg shadow-indigo-500/20"
          >
            <Plus size={16} />
            Create First Bundle
          </button>
        </div>
      )}
    </div>
  );
}
