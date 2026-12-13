package ai.civiclens.artifacts;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import java.io.*;import java.nio.file.*;import java.security.*;import java.time.Year;import java.util.HexFormat;import java.util.UUID;

@Component public class LocalArtifactStore implements ArtifactStore {
 private final Path root;
 public LocalArtifactStore(@Value("${civiclens.artifacts.root:/var/lib/civiclens/artifacts}") String root){this.root=Path.of(root).toAbsolutePath().normalize();}
 public ArtifactMetadata put(String scope,String domain,String filename,String mediaType,InputStream input,long maxBytes)throws Exception{
  if(!scope.matches("[A-Za-z0-9_-]{1,80}")||!domain.matches("[a-z]{2,32}")||filename.contains("..")||maxBytes<=0)throw new IllegalArgumentException("Invalid artifact metadata");
  String key=scope+"/"+domain+"/"+Year.now()+"/"+UUID.randomUUID()+"/"+Path.of(filename).getFileName();Path target=root.resolve(key).normalize();if(!target.startsWith(root))throw new SecurityException("Artifact path escapes root");Files.createDirectories(target.getParent());Path temp=Files.createTempFile(target.getParent(),".upload-",".tmp");MessageDigest digest=MessageDigest.getInstance("SHA-256");long total=0;
  try(OutputStream out=Files.newOutputStream(temp)){byte[] b=new byte[65536];int n;while((n=input.read(b))!=-1){total+=n;if(total>maxBytes)throw new IllegalArgumentException("Artifact exceeds size limit");digest.update(b,0,n);out.write(b,0,n);}}
  catch(Exception e){Files.deleteIfExists(temp);throw e;}Files.move(temp,target,StandardCopyOption.ATOMIC_MOVE);return new ArtifactMetadata(key,HexFormat.of().formatHex(digest.digest()),total,mediaType);
 }
 public InputStream get(String key)throws IOException{Path p=root.resolve(key).normalize();if(!p.startsWith(root))throw new SecurityException("Invalid artifact key");return Files.newInputStream(p);}
}
