import React, { useState, useCallback, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Search, Filter, X, ChevronDown, RefreshCw } from 'lucide-react';
import { cn } from '@/lib/utils';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover';
import { Badge } from '@/components/ui/badge';
import { Checkbox } from '@/components/ui/checkbox';
import { Label } from '@/components/ui/label';
import { Separator } from '@/components/ui/separator';

// Types for content analyzer
interface ContentItem {
  id: string;
  title: string;
  type: 'page' | 'post' | 'product' | 'media';
  status: 'published' | 'draft' | 'archived';
  author: string;
  createdAt: string;
  updatedAt: string;
  views?: number;
  wordCount?: number;
}

interface FilterState {
  search: string;
  type: string;
  status: string;
  author: string;
  dateRange: string;
}

interface ContentAnalyzerPageProps {
  className?: string;
}

const DEFAULT_FILTERS: FilterState = {
  search: '',
  type: 'all',
  status: 'all',
  author: 'all',
  dateRange: 'all',
};

export const ContentAnalyzerPage: React.FC<ContentAnalyzerPageProps> = ({
  className,
}) => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [filters, setFilters] = useState<FilterState>(() => ({
    search: searchParams.get('q') || DEFAULT_FILTERS.search,
    type: searchParams.get('type') || DEFAULT_FILTERS.type,
    status: searchParams.get('status') || DEFAULT_FILTERS.status,
    author: searchParams.get('author') || DEFAULT_FILTERS.author,
    dateRange: searchParams.get('date') || DEFAULT_FILTERS.dateRange,
  }));
  const [isFilterOpen, setIsFilterOpen] = useState(false);
  const [contentItems, setContentItems] = useState<ContentItem[]>([]);
  const [filteredItems, setFilteredItems] = useState<ContentItem[]>([]);
  const [isLoading, setIsLoading] = useState(false);

  // Sync filters to URL params
  useEffect(() => {
    const params = new URLSearchParams();
    if (filters.search) params.set('q', filters.search);
    if (filters.type !== 'all') params.set('type', filters.type);
    if (filters.status !== 'all') params.set('status', filters.status);
    if (filters.author !== 'all') params.set('author', filters.author);
    if (filters.dateRange !== 'all') params.set('date', filters.dateRange);
    setSearchParams(params, { replace: true });
  }, [filters, setSearchParams]);

  // Apply filters to content items
  const applyFilters = useCallback((items: ContentItem[], currentFilters: FilterState) => {
    return items.filter((item) => {
      // Search filter (searches title and author)
      if (currentFilters.search) {
        const searchLower = currentFilters.search.toLowerCase();
        const matchesTitle = item.title.toLowerCase().includes(searchLower);
        const matchesAuthor = item.author.toLowerCase().includes(searchLower);
        if (!matchesTitle && !matchesAuthor) return false;
      }

      // Type filter
      if (currentFilters.type !== 'all' && item.type !== currentFilters.type) {
        return false;
      }

      // Status filter
      if (currentFilters.status !== 'all' && item.status !== currentFilters.status) {
        return false;
      }

      // Author filter
      if (currentFilters.author !== 'all' && item.author !== currentFilters.author) {
        return false;
      }

      // Date range filter
      if (currentFilters.dateRange !== 'all') {
        const itemDate = new Date(item.createdAt);
        const now = new Date();
        const daysAgo = currentFilters.dateRange === '7d' ? 7 :
                       currentFilters.dateRange === '30d' ? 30 :
                       currentFilters.dateRange === '90d' ? 90 : 0;
        if (daysAgo > 0) {
          const cutoff = new Date(now.setDate(now.getDate() - daysAgo));
          if (itemDate < cutoff) return false;
        }
      }

      return true;
    });
  }, []);

  // Update filtered items when filters or content changes
  useEffect(() => {
    setFilteredItems(applyFilters(contentItems, filters));
  }, [contentItems, filters, applyFilters]);

  // Handle filter changes
  const handleFilterChange = useCallback((key: keyof FilterState, value: string) => {
    setFilters(prev => ({ ...prev, [key]: value }));
  }, []);

  // Clear all filters
  const handleClearFilters = useCallback(() => {
    setFilters(DEFAULT_FILTERS);
  }, []);

  // Clear specific filter
  const handleClearFilter = useCallback((key: keyof FilterState) => {
    setFilters(prev => ({ ...prev, [key]: DEFAULT_FILTERS[key] }));
  }, []);

  // Check if any filters are active
  const hasActiveFilters = Object.entries(filters).some(
    ([key, value]) => value !== DEFAULT_FILTERS[key as keyof FilterState]
  );

  // Get active filter count
  const activeFilterCount = Object.entries(filters).filter(
    ([key, value]) => value !== DEFAULT_FILTERS[key as keyof FilterState] && key !== 'search'
  ).length;

  // Mock data for demonstration
  useEffect(() => {
    setIsLoading(true);
    // Simulate API call
    setTimeout(() => {
      const mockData: ContentItem[] = [
        {
          id: '1',
          title: 'Getting Started Guide',
          type: 'page',
          status: 'published',
          author: 'John Doe',
          createdAt: '2024-03-15T10:00:00Z',
          updatedAt: '2024-03-16T14:30:00Z',
          views: 1250,
          wordCount: 2500,
        },
        {
          id: '2',
          title: 'Product Launch Announcement',
          type: 'post',
          status: 'draft',
          author: 'Jane Smith',
          createdAt: '2024-03-14T09:00:00Z',
          updatedAt: '2024-03-14T09:00:00Z',
          views: 0,
          wordCount: 800,
        },
        {
          id: '3',
          title: 'Premium Subscription',
          type: 'product',
          status: 'published',
          author: 'Admin',
          createdAt: '2024-02-28T16:00:00Z',
          updatedAt: '2024-03-10T11:00:00Z',
          views: 3420,
          wordCount: 150,
        },
        {
          id: '4',
          title: 'Company Logo',
          type: 'media',
          status: 'published',
          author: 'Design Team',
          createdAt: '2024-01-15T08:00:00Z',
          updatedAt: '2024-01-15T08:00:00Z',
          views: 5000,
        },
        {
          id: '5',
          title: 'API Documentation',
          type: 'page',
          status: 'archived',
          author: 'John Doe',
          createdAt: '2023-12-01T12:00:00Z',
          updatedAt: '2024-02-20T15:00:00Z',
          views: 890,
          wordCount: 5000,
        },
      ];
      setContentItems(mockData);
      setIsLoading(false);
    }, 500);
  }, []);

  // Get unique authors for filter dropdown
  const uniqueAuthors = Array.from(new Set(contentItems.map(item => item.author)));

  // Handle refresh
  const handleRefresh = useCallback(() => {
    setIsLoading(true);
    // Simulate refresh
    setTimeout(() => {
      setIsLoading(false);
    }, 500);
  }, []);

  return (
    <div className={cn('space-y-6', className)}>
      {/* Header */}
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Content Analyzer</h1>
          <p className="text-muted-foreground">
            Analyze and manage your content across all channels
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={handleRefresh}
          disabled={isLoading}
        >
          <RefreshCw className={cn('mr-2 h-4 w-4', isLoading && 'animate-spin')} />
          Refresh
        </Button>
      </div>

      {/* Search and Filter Bar */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center">
        {/* Search Input */}
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            type="text"
            placeholder="Search content by title or author..."
            value={filters.search}
            onChange={(e) => handleFilterChange('search', e.target.value)}
            className="pl-9 pr-9"
          />
          {filters.search && (
            <button
              onClick={() => handleClearFilter('search')}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>

        {/* Filter Button with Popover */}
        <Popover open={isFilterOpen} onOpenChange={setIsFilterOpen}>
          <PopoverTrigger asChild>
            <Button variant="outline" className="relative">
              <Filter className="mr-2 h-4 w-4" />
              Filters
              {activeFilterCount > 0 && (
                <Badge
                  variant="secondary"
                  className="ml-2 h-5 w-5 rounded-full p-0 text-xs"
                >
                  {activeFilterCount}
                </Badge>
              )}
              <ChevronDown className="ml-2 h-4 w-4" />
            </Button>
          </PopoverTrigger>
          <PopoverContent className="w-80" align="end">
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h4 className="font-medium">Filters</h4>
                {hasActiveFilters && (
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={handleClearFilters}
                    className="h-auto p-0 text-xs text-muted-foreground hover:text-foreground"
                  >
                    Clear all
                  </Button>
                )}
              </div>

              <Separator />

              {/* Content Type Filter */}
              <div className="space-y-2">
                <Label className="text-sm font-medium">Content Type</Label>
                <Select
                  value={filters.type}
                  onValueChange={(value) => handleFilterChange('type', value)}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Select type" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">All Types</SelectItem>
                    <SelectItem value="page">Pages</SelectItem>
                    <SelectItem value="post">Posts</SelectItem>
                    <SelectItem value="product">Products</SelectItem>
                    <SelectItem value="media">Media</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              {/* Status Filter */}
              <div className="space-y-2">
                <Label className="text-sm font-medium">Status</Label>
                <Select
                  value={filters.status}
                  onValueChange={(value) => handleFilterChange('status', value)}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Select status" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">All Statuses</SelectItem>
                    <SelectItem value="published">Published</SelectItem>
                    <SelectItem value="draft">Draft</SelectItem>
                    <SelectItem value="archived">Archived</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              {/* Author Filter */}
              <div className="space-y-2">
                <Label className="text-sm font-medium">Author</Label>
                <Select
                  value={filters.author}
                  onValueChange={(value) => handleFilterChange('author', value)}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Select author" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">All Authors</SelectItem>
                    {uniqueAuthors.map((author) => (
                      <SelectItem key={author} value={author}>
                        {author}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              {/* Date Range Filter */}
              <div className="space-y-2">
                <Label className="text-sm font-medium">Date Range</Label>
                <Select
                  value={filters.dateRange}
                  onValueChange={(value) => handleFilterChange('dateRange', value)}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Select date range" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">All Time</SelectItem>
                    <SelectItem value="7d">Last 7 Days</SelectItem>
                    <SelectItem value="30d">Last 30 Days</SelectItem>
                    <SelectItem value="90d">Last 90 Days</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
          </PopoverContent>
        </Popover>
      </div>

      {/* Active Filters Display */}
      {hasActiveFilters && (
        <div className="flex flex-wrap gap-2">
          {filters.search && (
            <Badge variant="secondary" className="gap-1">
              Search: {filters.search}
              <button
                onClick={() => handleClearFilter('search')}
                className="ml-1 hover:text-destructive"
              >
                <X className="h-3 w-3" />
              </button>
            </Badge>
          )}
          {filters.type !== 'all' && (
            <Badge variant="secondary" className="gap-1">
              Type: {filters.type}
              <button
                onClick={() => handleClearFilter('type')}
                className="ml-1 hover:text-destructive"
              >
                <X className="h-3 w-3" />
              </button>
            </Badge>
          )}
          {filters.status !== 'all' && (
            <Badge variant="secondary" className="gap-1">
              Status: {filters.status}
              <button
                onClick={() => handleClearFilter('status')}
                className="ml-1 hover:text-destructive"
              >
                <X className="h-3 w-3" />
              </button>
            </Badge>
          )}
          {filters.author !== 'all' && (
            <Badge variant="secondary" className="gap-1">
              Author: {filters.author}
              <button
                onClick={() => handleClearFilter('author')}
                className="ml-1 hover:text-destructive"
              >
                <X className="h-3 w-3" />
              </button>
            </Badge>
          )}
          {filters.dateRange !== 'all' && (
            <Badge variant="secondary" className="gap-1">
              Date: {filters.dateRange === '7d' ? 'Last 7 Days' :
                     filters.dateRange === '30d' ? 'Last 30 Days' : 'Last 90 Days'}
              <button
                onClick={() => handleClearFilter('dateRange')}
                className="ml-1 hover:text-destructive"
              >
                <X className="h-3 w-3" />
              </button>
            </Badge>
          )}
        </div>
      )}

      {/* Results Count */}
      <div className="text-sm text-muted-foreground">
        {isLoading ? (
          'Loading...'
        ) : (
          `Showing ${filteredItems.length} of ${contentItems.length} items`
        )}
      </div>

      {/* Content List */}
      <div className="rounded-md border">
        {isLoading ? (
          <div className="flex h-32 items-center justify-center">
            <RefreshCw className="h-6 w-6 animate-spin text-muted-foreground" />
          </div>
        ) : filteredItems.length === 0 ? (
          <div className="flex h-32 flex-col items-center justify-center gap-2 text-center">
            <p className="text-muted-foreground">No content found</p>
            {hasActiveFilters && (
              <Button variant="link" size="sm" onClick={handleClearFilters}>
                Clear filters
              </Button>
            )}
          </div>
        ) : (
          <div className="divide-y">
            {filteredItems.map((item) => (
              <div
                key={item.id}
                className="flex items-center justify-between p-4 hover:bg-muted/50"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="font-medium">{item.title}</span>
                    <Badge
                      variant={
                        item.status === 'published'
                          ? 'default'
                          : item.status === 'draft'
                          ? 'secondary'
                          : 'outline'
                      }
                    >
                      {item.status}
                    </Badge>
                    <Badge variant="outline">{item.type}</Badge>
                  </div>
                  <p className="text-sm text-muted-foreground">
                    By {item.author} • Updated{' '}
                    {new Date(item.updatedAt).toLocaleDateString()}
                  </p>
                </div>
                <div className="text-right text-sm text-muted-foreground">
                  {item.views !== undefined && (
                    <p>{item.views.toLocaleString()} views</p>
                  )}
                  {item.wordCount !== undefined && (
                    <p>{item.wordCount.toLocaleString()} words</p>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default ContentAnalyzerPage;
