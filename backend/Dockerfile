# One file for all services. Example: docker build --build-arg SERVICE=cart-service backend
# The first stage is the same for all of them, so Docker builds the code only once.
FROM maven:3.9-eclipse-temurin-21 AS build
WORKDIR /build
COPY . .
# The cache keeps the libraries between builds, also after a change of a pom.xml.
RUN --mount=type=cache,target=/root/.m2 mvn -q -B -T1C -DskipTests package

FROM eclipse-temurin:21-jre
RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --system --uid 10001 --create-home shopsphere \
    && mkdir /app /logs && chown shopsphere /app /logs
USER shopsphere
WORKDIR /app
ENV LOG_DIR=/logs SERVER_PORT=8080
EXPOSE 8080
# The serial garbage collector needs the least memory, which suits many small services.
ENTRYPOINT ["java", "-XX:+UseSerialGC", "-XX:MaxRAMPercentage=50", "-jar", "app.jar"]
ARG SERVICE
COPY --from=build --chown=shopsphere /build/${SERVICE}/target/${SERVICE}-*.jar app.jar
