const target = process.env.API_TARGET || 'http://localhost:3300';
module.exports = { '/api/**': { target, secure: false, changeOrigin: true }, '/health': { target, secure: false, changeOrigin: true } };
