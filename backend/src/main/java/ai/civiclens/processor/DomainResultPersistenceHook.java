package ai.civiclens.processor;

import java.util.UUID;

/** Optional domain-owned projection invoked inside the core fenced result transaction. */
public interface DomainResultPersistenceHook {
    boolean supports(String domain);
    void persist(UUID jobId, String resultJson);
}
