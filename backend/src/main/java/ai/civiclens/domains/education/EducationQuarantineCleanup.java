package ai.civiclens.domains.education;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.UUID;

/** Remove rejected image bytes; retain only the audit record and integrity hash. */
@Service
public class EducationQuarantineCleanup {
    private static final Logger log=LoggerFactory.getLogger(EducationQuarantineCleanup.class);
    private final Path root;
    private final JdbcTemplate db;
    public EducationQuarantineCleanup(JdbcTemplate db,@Value("${civiclens.artifacts.root:/var/lib/civiclens/artifacts}") String root){
        this.db=db;this.root=Path.of(root).toAbsolutePath().normalize();
    }
    @Scheduled(fixedDelay=60000,initialDelay=60000)
    @Transactional(propagation=Propagation.REQUIRES_NEW)
    public void purgeRejected(){
        var rows=db.query("""
          select p.id,a.storage_key from education.photo p join core.artifact a on a.id=p.artifact_id
          where p.privacy_state='REJECTED' and p.purged_at is null limit 100
          """,(rs,n)->new Object[]{rs.getObject(1,UUID.class),rs.getString(2)});
        for(var row:rows){
            String key=(String)row[1];
            if(!key.startsWith("education-input/education/") || key.contains("..") || key.contains("\\")){
                log.error("Rejected Education photo has an invalid storage scope");continue;
            }
            Path target=root.resolve(key).normalize();
            if(!target.startsWith(root.resolve("education-input/education"))) continue;
            try{
                Files.deleteIfExists(target);
                db.update("update education.photo set purged_at=now() where id=? and privacy_state='REJECTED'",row[0]);
            }catch(IOException ex){log.warn("Unable to purge rejected Education photo {}",row[0]);}
        }
    }
}
