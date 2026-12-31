# Build in the folder "infrastructure": docker build -f aws/alertmanager/Dockerfile .
FROM prom/alertmanager:v0.35.1
COPY alertmanager/alertmanager.yml /etc/alertmanager/alertmanager.yml
# The same configuration as on a laptop, with the name of AMS on AWS.
RUN sed -i 's/ams-api:8000/ams-api.shopsphere.internal:8000/' /etc/alertmanager/alertmanager.yml \
 && /bin/amtool check-config /etc/alertmanager/alertmanager.yml
ENTRYPOINT ["/bin/sh", "-c", "printf '%s' \"$AMS_ALERT_WEBHOOK_TOKEN\" > /tmp/webhook-token && exec /bin/alertmanager --config.file=/etc/alertmanager/alertmanager.yml --storage.path=/alertmanager"]
