# Build in the folder "infrastructure": docker build -f aws/prometheus/Dockerfile .
FROM prom/prometheus:v3.0.1
COPY aws/prometheus/prometheus.yml prometheus/alerts.yml /etc/prometheus/
RUN ["/bin/promtool", "check", "config", "--syntax-only", "/etc/prometheus/prometheus.yml"]
# Prometheus reads the password from a file.
ENTRYPOINT ["/bin/sh", "-c", "printf '%s' \"$ACTUATOR_PASSWORD\" > /tmp/actuator-password && exec /bin/prometheus --config.file=/etc/prometheus/prometheus.yml --storage.tsdb.path=/prometheus --storage.tsdb.retention.time=15d"]
