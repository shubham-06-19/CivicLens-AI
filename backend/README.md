# Backend foundation

Java 25 / Spring Boot 3.5.3 application. Build from repository root with:

```sh
JAVA_HOME=/Library/Java/JavaVirtualMachines/jdk-25.jdk/Contents/Home mvn -f backend/pom.xml clean verify
```

Configure `DATABASE_URL`, `DATABASE_USER`, `DATABASE_PASSWORD`, `OIDC_ISSUER_URI`, and `OIDC_AUDIENCE`. The service binds 8080 by default. Flyway owns `core` migrations in `backend/src/main/resources/db/migration`; PostGIS must be enabled in the target PostgreSQL service. Actuator health probes are exposed. Domain packages are reserved and contain no scientific domain implementations.

Docker/PostgreSQL was unavailable during CL-D01-006A; database migration/repository integration has not been verified. See `backend/evidence/CL-D01-006A.md`.
