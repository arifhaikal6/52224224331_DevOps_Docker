# Web server Nginx kecil yang berjalan sebagai user biasa, bukan root
FROM nginxinc/nginx-unprivileged:1.27-alpine

# Tetapan server jarang berubah, jadi disalin dahulu supaya kekal dalam cache
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Laman web disalin akhir sekali kerana inilah yang kerap berubah
COPY index.html /usr/share/nginx/html/index.html

EXPOSE 8080

HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
    CMD ["wget", "-q", "-O", "/dev/null", "http://127.0.0.1:8080/health"]
