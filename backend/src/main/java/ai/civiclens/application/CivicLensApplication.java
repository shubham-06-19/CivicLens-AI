package ai.civiclens.application;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication(scanBasePackages = "ai.civiclens")
public class CivicLensApplication {
    public static void main(String[] args) { SpringApplication.run(CivicLensApplication.class, args); }
}
