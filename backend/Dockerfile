FROM maven:3.9.14-eclipse-temurin-25 AS build
WORKDIR /workspace
COPY backend/pom.xml backend/pom.xml
COPY backend/src backend/src
RUN mvn -B -ntp -f backend/pom.xml clean verify

FROM eclipse-temurin:25-jre-jammy
RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system --gid 2000 artifactshare \
    && groupadd --system civiclens && useradd --system --gid civiclens --groups artifactshare --create-home civiclens \
    && mkdir -p /var/lib/civiclens/artifacts && chown -R civiclens:artifactshare /var/lib/civiclens \
    && chmod 2770 /var/lib/civiclens/artifacts
WORKDIR /app
COPY --from=build --chown=civiclens:civiclens /workspace/backend/target/civiclens-backend-0.1.0-SNAPSHOT.jar /app/app.jar
USER civiclens
EXPOSE 8080
HEALTHCHECK --interval=20s --timeout=4s --start-period=45s --retries=5 CMD curl --fail --silent http://127.0.0.1:8080/actuator/health/readiness >/dev/null || exit 1
ENTRYPOINT ["java","-XX:MaxRAMPercentage=70","-jar","/app/app.jar"]
