# Keycloak with our settings built in. "build" prepares it once, so that it starts in seconds.
FROM quay.io/keycloak/keycloak:26.8.4
ENV KC_DB=postgres KC_HEALTH_ENABLED=true KC_METRICS_ENABLED=true KC_EVENT_METRICS_USER_ENABLED=true
COPY realm.json /opt/keycloak/data/import/realm.json
RUN /opt/keycloak/bin/kc.sh build
# Without the secrets it must not start, because then everybody could sign in as a service.
ENTRYPOINT ["sh", "-c", ": ${ORDER_SERVICE_SECRET:?is missing} ${CUSTOMER_SERVICE_SECRET:?is missing} && exec /opt/keycloak/bin/kc.sh start --optimized --import-realm"]
