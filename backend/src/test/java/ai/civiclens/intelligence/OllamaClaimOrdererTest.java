package ai.civiclens.intelligence;

import ai.civiclens.intelligence.IntelligenceTypes.Claim;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;

class OllamaClaimOrdererTest {
    @Test void disabledOrUnpinnedModelUsesDeterministicFallback(){
        var claims=List.of(new Claim("one",UUID.randomUUID()),new Claim("two",UUID.randomUUID()));
        for(var adapter:List.of(new OllamaClaimOrderer(new ObjectMapper(),false,"http://127.0.0.1:11434","qwen2.5:7b",""),
                new OllamaClaimOrderer(new ObjectMapper(),true,"http://127.0.0.1:11434","qwen2.5:7b",""))) {
            var result=adapter.order(claims);assertEquals("DETERMINISTIC",result.mode());assertEquals(claims,result.claims());assertNull(result.model());
        }
    }
    @Test void mockedOllamaResponseMustBeAnExactPermutation() throws Exception {
        var server=com.sun.net.httpserver.HttpServer.create(new java.net.InetSocketAddress("127.0.0.1",0),0);
        String digest="a".repeat(64);
        var response=new java.util.concurrent.atomic.AtomicReference<>("{\"order\":[1,0]}");
        server.createContext("/api/tags",exchange->{
            byte[] body=("{\"models\":[{\"name\":\"qwen2.5:7b\",\"digest\":\"sha256:"+digest+"\"}]}").getBytes(java.nio.charset.StandardCharsets.UTF_8);
            exchange.sendResponseHeaders(200,body.length);try(var out=exchange.getResponseBody()){out.write(body);}
        });
        server.createContext("/api/generate",exchange->{
            var json=new ObjectMapper();var body=json.writeValueAsBytes(Map.of("response",response.get()));
            exchange.sendResponseHeaders(200,body.length);try(var out=exchange.getResponseBody()){out.write(body);}
        });
        server.start();
        try {
            var claims=List.of(new Claim("one",UUID.randomUUID()),new Claim("two",UUID.randomUUID()));
            var adapter=new OllamaClaimOrderer(new ObjectMapper(),true,"http://127.0.0.1:"+server.getAddress().getPort(),"qwen2.5:7b",digest);
            var result=adapter.order(claims);
            assertEquals("LOCAL_MODEL_ORDERED",result.mode());assertEquals(List.of(claims.get(1),claims.get(0)),result.claims());
            response.set("{\"order\":[0,0]}");
            assertEquals("DETERMINISTIC",adapter.order(claims).mode());
            response.set("{\"order\":[0,99]}");
            assertEquals(claims,adapter.order(claims).claims());
        } finally { server.stop(0); }
    }
    @Test void remoteEndpointIsRejected(){
        var claims=List.of(new Claim("one",UUID.randomUUID()),new Claim("two",UUID.randomUUID()));
        var result=new OllamaClaimOrderer(new ObjectMapper(),true,"http://example.com","qwen2.5:7b","a".repeat(64)).order(claims);
        assertEquals("DETERMINISTIC",result.mode());assertEquals(claims,result.claims());
    }
}
