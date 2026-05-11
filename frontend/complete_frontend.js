// Complete React Frontend for Credit Card Payment System
// This is a fully functional single-file React application

const { useState, useEffect, createContext, useContext } = React;
const { createRoot } = ReactDOM;
const { BrowserRouter, Routes, Route, Navigate, Link, useNavigate } = ReactRouterDOM;

// API Configuration
const API_BASE_URL = window.location.origin.includes('localhost')
    ? 'http://localhost:8000/api'
    : '/api';

const api = axios.create({
    baseURL: API_BASE_URL,
    timeout: 30000
});

// Add token to requests
api.interceptors.request.use(config => {
    const token = localStorage.getItem('access_token');
    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
});

// Handle token refresh
api.interceptors.response.use(
    response => response,
    async error => {
        const originalRequest = error.config;
        if (error.response?.status === 401 && !originalRequest._retry) {
            originalRequest._retry = true;
            const refreshToken = localStorage.getItem('refresh_token');
            if (refreshToken) {
                try {
                    const response = await axios.post(`${API_BASE_URL}/auth/login/refresh/`, {
                        refresh: refreshToken
                    });
                    localStorage.setItem('access_token', response.data.access);
                    originalRequest.headers.Authorization = `Bearer ${response.data.access}`;
                    return api(originalRequest);
                } catch (refreshError) {
                    localStorage.clear();
                    window.location.href = '/login';
                }
            }
        }
        return Promise.reject(error);
    }
);

// Toast notifications (simplified)
const showToast = (message, type = 'success') => {
    const toast = document.createElement('div');
    toast.className = `fixed top-4 right-4 z-50 px-6 py-3 rounded-lg text-white font-medium ${
        type === 'success' ? 'bg-green-500' : type === 'error' ? 'bg-red-500' : 'bg-blue-500'
    } animate-fade-in`;
    toast.textContent = message;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 3000);
};

// Auth Context
const AuthContext = createContext(null);

const AuthProvider = ({ children }) => {
    const [user, setUser] = useState(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const token = localStorage.getItem('access_token');
        if (token) {
            fetchUser();
        } else {
            setLoading(false);
        }
    }, []);

    const fetchUser = async () => {
        try {
            const response = await api.get('/auth/profile/');
            setUser(response.data);
        } catch (error) {
            localStorage.clear();
        } finally {
            setLoading(false);
        }
    };

    const login = async (email, password) => {
        try {
            const response = await api.post('/auth/login/', { email, password });
            const { access, refresh, user } = response.data;
            localStorage.setItem('access_token', access);
            localStorage.setItem('refresh_token', refresh);
            setUser(user);
            showToast('Login successful!', 'success');
            return true;
        } catch (error) {
            showToast(error.response?.data?.error || 'Login failed', 'error');
            return false;
        }
    };

    const register = async (name, email, password) => {
        try {
            const response = await api.post('/auth/register/', { name, email, password, password_confirm: password });
            const { access, refresh, user } = response.data;
            localStorage.setItem('access_token', access);
            localStorage.setItem('refresh_token', refresh);
            setUser(user);
            showToast('Registration successful!', 'success');
            return true;
        } catch (error) {
            showToast(error.response?.data?.email?.[0] || 'Registration failed', 'error');
            return false;
        }
    };

    const logout = async () => {
        try {
            await api.post('/auth/logout/', { refresh: localStorage.getItem('refresh_token') });
        } catch (error) {}
        localStorage.clear();
        setUser(null);
        showToast('Logged out successfully', 'success');
    };

    return (
        <AuthContext.Provider value={{ user, login, register, logout, loading }}>
            {children}
        </AuthContext.Provider>
    );
};

const useAuth = () => useContext(AuthContext);

// Private Route Component
const PrivateRoute = ({ children, adminOnly = false }) => {
    const { user, loading } = useAuth();

    if (loading) {
        return <div className="min-h-screen flex items-center justify-center"><div className="loading-spinner"></div></div>;
    }

    if (!user) return <Navigate to="/login" />;
    if (adminOnly && user.role !== 'ADMIN') return <Navigate to="/" />;
    return children;
};

// Pages
const Login = () => {
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [loading, setLoading] = useState(false);
    const { login } = useAuth();
    const navigate = useNavigate();

    const handleSubmit = async (e) => {
        e.preventDefault();
        setLoading(true);
        const success = await login(email, password);
        setLoading(false);
        if (success) navigate('/');
    };

    return (
        <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 flex items-center justify-center p-4">
            <div className="bg-white rounded-2xl shadow-xl max-w-md w-full p-8">
                <div className="text-center mb-8">
                    <h1 className="text-3xl font-bold text-gray-800">💳 Payment System</h1>
                    <p className="text-gray-600 mt-2">Sign in to your account</p>
                </div>
                <form onSubmit={handleSubmit} className="space-y-5">
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">Email</label>
                        <input
                            type="email"
                            required
                            value={email}
                            onChange={(e) => setEmail(e.target.value)}
                            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                            placeholder="admin@example.com"
                        />
                    </div>
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">Password</label>
                        <input
                            type="password"
                            required
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                            placeholder="••••••••"
                        />
                    </div>
                    <button
                        type="submit"
                        disabled={loading}
                        className="w-full bg-blue-600 text-white py-2 rounded-lg hover:bg-blue-700 transition disabled:opacity-50 font-medium"
                    >
                        {loading ? 'Signing in...' : 'Sign In'}
                    </button>
                </form>
                <p className="text-center mt-6 text-sm text-gray-600">
                    Don't have an account?{' '}
                    <Link to="/register" className="text-blue-600 hover:underline">Register</Link>
                </p>
                <div className="mt-4 p-3 bg-gray-50 rounded-lg text-xs text-gray-500">
                    <p className="font-semibold mb-1">Demo Credentials:</p>
                    <p>Admin: admin@example.com / Admin@123456</p>
                    <p>User: user@example.com / User@123456</p>
                </div>
            </div>
        </div>
    );
};

const Register = () => {
    const [name, setName] = useState('');
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [loading, setLoading] = useState(false);
    const { register } = useAuth();
    const navigate = useNavigate();

    const handleSubmit = async (e) => {
        e.preventDefault();
        setLoading(true);
        const success = await register(name, email, password);
        setLoading(false);
        if (success) navigate('/');
    };

    return (
        <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 flex items-center justify-center p-4">
            <div className="bg-white rounded-2xl shadow-xl max-w-md w-full p-8">
                <div className="text-center mb-8">
                    <h1 className="text-3xl font-bold text-gray-800">Create Account</h1>
                    <p className="text-gray-600 mt-2">Join our payment system</p>
                </div>
                <form onSubmit={handleSubmit} className="space-y-5">
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">Full Name</label>
                        <input
                            type="text"
                            required
                            value={name}
                            onChange={(e) => setName(e.target.value)}
                            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                            placeholder="John Doe"
                        />
                    </div>
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">Email</label>
                        <input
                            type="email"
                            required
                            value={email}
                            onChange={(e) => setEmail(e.target.value)}
                            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                            placeholder="john@example.com"
                        />
                    </div>
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">Password</label>
                        <input
                            type="password"
                            required
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                            placeholder="Min 8 characters"
                        />
                    </div>
                    <button
                        type="submit"
                        disabled={loading}
                        className="w-full bg-blue-600 text-white py-2 rounded-lg hover:bg-blue-700 transition disabled:opacity-50 font-medium"
                    >
                        {loading ? 'Creating account...' : 'Register'}
                    </button>
                </form>
                <p className="text-center mt-6 text-sm text-gray-600">
                    Already have an account?{' '}
                    <Link to="/login" className="text-blue-600 hover:underline">Sign In</Link>
                </p>
            </div>
        </div>
    );
};

const Dashboard = () => {
    const { user, logout } = useAuth();
    const [cards, setCards] = useState([]);
    const [transactions, setTransactions] = useState([]);
    const navigate = useNavigate();

    useEffect(() => {
        fetchCards();
        fetchTransactions();
    }, []);

    const fetchCards = async () => {
        try {
            const response = await api.get('/cards/');
            setCards(response.data);
        } catch (error) {}
    };

    const fetchTransactions = async () => {
        try {
            const response = await api.get('/transactions/history/?page=1&page_size=5');
            setTransactions(response.data.results || []);
        } catch (error) {}
    };

    const totalSpent = transactions.reduce((sum, t) => sum + (t.status === 'SUCCESS' ? parseFloat(t.amount) : 0), 0);

    return (
        <div className="min-h-screen bg-gray-50">
            <nav className="bg-white shadow-sm">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                    <div className="flex justify-between h-16">
                        <div className="flex items-center space-x-8">
                            <h1 className="text-xl font-bold text-gray-800">💳 Payment System</h1>
                            <div className="hidden md:flex space-x-4">
                                <Link to="/" className="text-gray-700 hover:text-gray-900 px-3 py-2">Dashboard</Link>
                                <Link to="/add-card" className="text-gray-700 hover:text-gray-900 px-3 py-2">Add Card</Link>
                                <Link to="/pay" className="text-gray-700 hover:text-gray-900 px-3 py-2">Pay</Link>
                                <Link to="/transactions" className="text-gray-700 hover:text-gray-900 px-3 py-2">History</Link>
                                {user?.role === 'ADMIN' && (
                                    <Link to="/admin" className="text-gray-700 hover:text-gray-900 px-3 py-2">Admin</Link>
                                )}
                            </div>
                        </div>
                        <div className="flex items-center space-x-4">
                            <span className="text-sm text-gray-600">Welcome, {user?.name}</span>
                            <button onClick={logout} className="text-red-600 hover:text-red-800">Logout</button>
                        </div>
                    </div>
                </div>
            </nav>

            <div className="max-w-7xl mx-auto py-6 px-4 sm:px-6 lg:px-8">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
                    <div className="bg-white rounded-lg shadow p-6">
                        <div className="text-sm text-gray-500">Total Cards</div>
                        <div className="text-3xl font-bold text-gray-800">{cards.length}</div>
                    </div>
                    <div className="bg-white rounded-lg shadow p-6">
                        <div className="text-sm text-gray-500">Total Spent</div>
                        <div className="text-3xl font-bold text-gray-800">${totalSpent.toFixed(2)}</div>
                    </div>
                    <div className="bg-white rounded-lg shadow p-6">
                        <div className="text-sm text-gray-500">Transactions</div>
                        <div className="text-3xl font-bold text-gray-800">{transactions.length}</div>
                    </div>
                </div>

                <div className="bg-white rounded-lg shadow">
                    <div className="px-6 py-4 border-b">
                        <h2 className="text-lg font-semibold">Recent Transactions</h2>
                    </div>
                    <div className="divide-y">
                        {transactions.map(t => (
                            <div key={t.id} className="px-6 py-4 flex justify-between items-center">
                                <div>
                                    <p className="font-medium">${parseFloat(t.amount).toFixed(2)}</p>
                                    <p className="text-sm text-gray-500">Card ending in {t.card_last4}</p>
                                </div>
                                <div className="text-right">
                                    <span className={`inline-block px-2 py-1 text-xs rounded ${
                                        t.status === 'SUCCESS' ? 'bg-green-100 text-green-800' :
                                        t.status === 'FAILED' ? 'bg-red-100 text-red-800' : 'bg-yellow-100 text-yellow-800'
                                    }`}>{t.status}</span>
                                    <p className="text-xs text-gray-400 mt-1">{new Date(t.created_at).toLocaleDateString()}</p>
                                </div>
                            </div>
                        ))}
                        {transactions.length === 0 && (
                            <div className="px-6 py-8 text-center text-gray-500">No transactions yet</div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
};

const AddCard = () => {
    const navigate = useNavigate();
    const [formData, setFormData] = useState({ card_number: '', expiry_date: '', card_holder: '', cvv: '' });
    const [loading, setLoading] = useState(false);

    const handleSubmit = async (e) => {
        e.preventDefault();
        setLoading(true);
        try {
            await api.post('/cards/', formData);
            showToast('Card added successfully!', 'success');
            navigate('/');
        } catch (error) {
            showToast(error.response?.data?.error || 'Failed to add card', 'error');
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="min-h-screen bg-gray-50 py-12">
            <div className="max-w-md mx-auto bg-white rounded-lg shadow p-8">
                <h2 className="text-2xl font-bold mb-6">Add New Card</h2>
                <form onSubmit={handleSubmit} className="space-y-4">
                    <div>
                        <label className="block text-sm font-medium mb-1">Card Number</label>
                        <input type="text" required name="card_number" value={formData.card_number}
                            onChange={e => setFormData({...formData, card_number: e.target.value})}
                            className="w-full px-4 py-2 border rounded-lg" placeholder="4111 1111 1111 1111"/>
                    </div>
                    <div>
                        <label className="block text-sm font-medium mb-1">Expiry Date</label>
                        <input type="text" required name="expiry_date" value={formData.expiry_date}
                            onChange={e => setFormData({...formData, expiry_date: e.target.value})}
                            className="w-full px-4 py-2 border rounded-lg" placeholder="MM/YYYY"/>
                    </div>
                    <div>
                        <label className="block text-sm font-medium mb-1">Cardholder Name</label>
                        <input type="text" required name="card_holder" value={formData.card_holder}
                            onChange={e => setFormData({...formData, card_holder: e.target.value})}
                            className="w-full px-4 py-2 border rounded-lg" placeholder="JOHN DOE"/>
                    </div>
                    <div>
                        <label className="block text-sm font-medium mb-1">CVV</label>
                        <input type="password" required maxLength="4" name="cvv" value={formData.cvv}
                            onChange={e => setFormData({...formData, cvv: e.target.value})}
                            className="w-full px-4 py-2 border rounded-lg" placeholder="123"/>
                    </div>
                    <div className="flex gap-3 pt-4">
                        <button type="submit" disabled={loading}
                            className="flex-1 bg-blue-600 text-white py-2 rounded-lg hover:bg-blue-700 disabled:opacity-50">
                            {loading ? 'Adding...' : 'Add Card'}
                        </button>
                        <button type="button" onClick={() => navigate('/')}
                            className="flex-1 bg-gray-200 text-gray-700 py-2 rounded-lg hover:bg-gray-300">
                            Cancel
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
};

const MakePayment = () => {
    const navigate = useNavigate();
    const [cards, setCards] = useState([]);
    const [formData, setFormData] = useState({ card_id: '', amount: '', cvv: '' });
    const [loading, setLoading] = useState(false);

    useEffect(() => {
        api.get('/cards/').then(res => setCards(res.data)).catch(() => {});
    }, []);

    const handleSubmit = async (e) => {
        e.preventDefault();
        setLoading(true);
        try {
            const response = await api.post('/transactions/pay/', formData);
            if (response.data.status === 'SUCCESS') {
                showToast('Payment successful!', 'success');
            } else {
                showToast('Payment failed', 'error');
            }
            navigate('/transactions');
        } catch (error) {
            showToast('Payment failed', 'error');
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="min-h-screen bg-gray-50 py-12">
            <div className="max-w-md mx-auto bg-white rounded-lg shadow p-8">
                <h2 className="text-2xl font-bold mb-6">Make Payment</h2>
                <form onSubmit={handleSubmit} className="space-y-4">
                    <div>
                        <label className="block text-sm font-medium mb-1">Select Card</label>
                        <select required value={formData.card_id}
                            onChange={e => setFormData({...formData, card_id: e.target.value})}
                            className="w-full px-4 py-2 border rounded-lg">
                            <option value="">Select a card</option>
                            {cards.map(card => (
                                <option key={card.id} value={card.id}>{card.masked_card} - {card.expiry_date}</option>
                            ))}
                        </select>
                    </div>
                    <div>
                        <label className="block text-sm font-medium mb-1">Amount ($)</label>
                        <input type="number" required step="0.01" min="0.01" value={formData.amount}
                            onChange={e => setFormData({...formData, amount: e.target.value})}
                            className="w-full px-4 py-2 border rounded-lg" placeholder="0.00"/>
                    </div>
                    <div>
                        <label className="block text-sm font-medium mb-1">CVV</label>
                        <input type="password" required maxLength="4" value={formData.cvv}
                            onChange={e => setFormData({...formData, cvv: e.target.value})}
                            className="w-full px-4 py-2 border rounded-lg" placeholder="123"/>
                    </div>
                    <div className="flex gap-3 pt-4">
                        <button type="submit" disabled={loading}
                            className="flex-1 bg-green-600 text-white py-2 rounded-lg hover:bg-green-700 disabled:opacity-50">
                            {loading ? 'Processing...' : 'Pay Now'}
                        </button>
                        <button type="button" onClick={() => navigate('/')}
                            className="flex-1 bg-gray-200 text-gray-700 py-2 rounded-lg hover:bg-gray-300">
                            Cancel
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
};

const Transactions = () => {
    const [transactions, setTransactions] = useState([]);
    const [loading, setLoading] = useState(true);
    const [statusFilter, setStatusFilter] = useState('');

    useEffect(() => {
        fetchTransactions();
    }, [statusFilter]);

    const fetchTransactions = async () => {
        setLoading(true);
        try {
            const url = `/transactions/history/?page=1&page_size=20${statusFilter ? `&status=${statusFilter}` : ''}`;
            const response = await api.get(url);
            setTransactions(response.data.results || []);
        } catch (error) {}
        setLoading(false);
    };

    return (
        <div className="min-h-screen bg-gray-50">
            <div className="max-w-7xl mx-auto py-6 px-4">
                <div className="bg-white rounded-lg shadow">
                    <div className="px-6 py-4 border-b flex justify-between items-center">
                        <h2 className="text-xl font-semibold">Transaction History</h2>
                        <select value={statusFilter} onChange={e => setStatusFilter(e.target.value)}
                            className="px-3 py-1 border rounded-lg">
                            <option value="">All</option>
                            <option value="SUCCESS">Success</option>
                            <option value="FAILED">Failed</option>
                            <option value="PENDING">Pending</option>
                        </select>
                    </div>
                    {loading ? (
                        <div className="p-12 text-center"><div className="loading-spinner mx-auto"></div></div>
                    ) : (
                        <div className="divide-y">
                            {transactions.map(t => (
                                <div key={t.id} className="px-6 py-4">
                                    <div className="flex justify-between items-start">
                                        <div>
                                            <p className="font-mono text-sm text-gray-500">{t.transaction_id.substring(0, 13)}...</p>
                                            <p className="text-lg font-bold">${parseFloat(t.amount).toFixed(2)}</p>
                                            <p className="text-sm text-gray-500">Card ending in {t.card_last4}</p>
                                        </div>
                                        <div className="text-right">
                                            <span className={`inline-block px-3 py-1 text-sm rounded-full ${
                                                t.status === 'SUCCESS' ? 'bg-green-100 text-green-800' :
                                                t.status === 'FAILED' ? 'bg-red-100 text-red-800' : 'bg-yellow-100 text-yellow-800'
                                            }`}>{t.status}</span>
                                            <p className="text-xs text-gray-400 mt-1">{new Date(t.created_at).toLocaleString()}</p>
                                        </div>
                                    </div>
                                </div>
                            ))}
                            {transactions.length === 0 && (
                                <div className="p-12 text-center text-gray-500">No transactions found</div>
                            )}
                        </div>
                    )}
                    <div className="px-6 py-4 border-t">
                        <button onClick={() => window.history.back()} className="text-blue-600 hover:underline">← Back</button>
                    </div>
                </div>
            </div>
        </div>
    );
};

const AdminDashboard = () => {
    const [analytics, setAnalytics] = useState(null);
    const navigate = useNavigate();

    useEffect(() => {
        fetchAnalytics();
    }, []);

    const fetchAnalytics = async () => {
        try {
            const response = await api.get('/admin/dashboard/');
            setAnalytics(response.data);
        } catch (error) {}
    };

    const handleExport = async () => {
        try {
            const response = await api.get('/admin/export/', { responseType: 'blob' });
            const url = window.URL.createObjectURL(new Blob([response.data]));
            const link = document.createElement('a');
            link.href = url;
            link.setAttribute('download', 'transactions.csv');
            document.body.appendChild(link);
            link.click();
            link.remove();
            showToast('Exported successfully', 'success');
        } catch (error) {
            showToast('Export failed', 'error');
        }
    };

    if (!analytics) return <div className="min-h-screen flex items-center justify-center"><div className="loading-spinner"></div></div>;

    return (
        <div className="min-h-screen bg-gray-50">
            <nav className="bg-white shadow-sm">
                <div className="max-w-7xl mx-auto px-4 py-3 flex justify-between">
                    <h1 className="text-xl font-bold">Admin Dashboard</h1>
                    <div className="space-x-4">
                        <Link to="/" className="text-gray-600 hover:text-gray-800">User View</Link>
                        <button onClick={() => {localStorage.clear(); window.location.href='/login';}} className="text-red-600">Logout</button>
                    </div>
                </div>
            </nav>

            <div className="max-w-7xl mx-auto py-6 px-4">
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
                    <div className="bg-white rounded-lg shadow p-4">
                        <div className="text-sm text-gray-500">Total Transactions</div>
                        <div className="text-2xl font-bold">{analytics.total_transactions}</div>
                    </div>
                    <div className="bg-white rounded-lg shadow p-4">
                        <div className="text-sm text-gray-500">Success Rate</div>
                        <div className="text-2xl font-bold text-green-600">{analytics.success_rate.toFixed(1)}%</div>
                    </div>
                    <div className="bg-white rounded-lg shadow p-4">
                        <div className="text-sm text-gray-500">Total Revenue</div>
                        <div className="text-2xl font-bold">${analytics.total_amount.toFixed(2)}</div>
                    </div>
                    <div className="bg-white rounded-lg shadow p-4">
                        <div className="text-sm text-gray-500">Today's Revenue</div>
                        <div className="text-2xl font-bold">${analytics.today_amount.toFixed(2)}</div>
                    </div>
                </div>

                <div className="bg-white rounded-lg shadow mb-8">
                    <div className="px-6 py-4 border-b flex justify-between items-center">
                        <h2 className="text-lg font-semibold">Recent Transactions</h2>
                        <button onClick={handleExport} className="bg-blue-600 text-white px-4 py-1 rounded hover:bg-blue-700">Export CSV</button>
                    </div>
                    <div className="divide-y">
                        {analytics.recent_transactions?.map(t => (
                            <div key={t.transaction_id} className="px-6 py-3 flex justify-between items-center">
                                <div>
                                    <p className="font-medium">{t.user_email}</p>
                                    <p className="text-sm text-gray-500">${t.amount}</p>
                                </div>
                                <div className="text-right">
                                    <span className={`text-sm ${t.status === 'SUCCESS' ? 'text-green-600' : 'text-red-600'}`}>{t.status}</span>
                                    <p className="text-xs text-gray-400">{new Date(t.created_at).toLocaleString()}</p>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            </div>
        </div>
    );
};

// Main App Component
const App = () => {
    return (
        <AuthProvider>
            <BrowserRouter>
                <Routes>
                    <Route path="/login" element={<Login />} />
                    <Route path="/register" element={<Register />} />
                    <Route path="/" element={<PrivateRoute><Dashboard /></PrivateRoute>} />
                    <Route path="/add-card" element={<PrivateRoute><AddCard /></PrivateRoute>} />
                    <Route path="/pay" element={<PrivateRoute><MakePayment /></PrivateRoute>} />
                    <Route path="/transactions" element={<PrivateRoute><Transactions /></PrivateRoute>} />
                    <Route path="/admin" element={<PrivateRoute adminOnly><AdminDashboard /></PrivateRoute>} />
                </Routes>
            </BrowserRouter>
        </AuthProvider>
    );
};

// Render the app
const root = createRoot(document.getElementById('root'));
root.render(<App />);