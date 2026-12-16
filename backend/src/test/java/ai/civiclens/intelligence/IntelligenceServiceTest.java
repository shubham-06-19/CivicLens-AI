package ai.civiclens.intelligence;

import ai.civiclens.intelligence.IntelligenceTypes.*;
import org.junit.jupiter.api.Test;
import org.springframework.web.server.ResponseStatusException;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class IntelligenceServiceTest {
    private final IntelligenceRepository repo=mock(IntelligenceRepository.class);
    private final ClaimOrderer orderer=claims->new ClaimOrderer.Result(claims,"DETERMINISTIC",null,null,0);
    private final IntelligenceService service=new IntelligenceService(repo,orderer,new IntelligenceEngine(List.of(new BatchEvidenceAdapters.Water())));
    @Test void deniedAreaNeverRetrievesOrPersistsFindings(){
        UUID area=UUID.randomUUID();
        assertThrows(ResponseStatusException.class,()->service.query(new Request("Water area",area,null,null,null),"other",false));
        verify(repo).canRead(area,"other",false);verifyNoMoreInteractions(repo);
    }
    @Test void everyAdditionalAreaMustBeAuthorizedBeforeRetrieval(){
        UUID area=UUID.randomUUID(),other=UUID.randomUUID();
        when(repo.canRead(area,"owner",false)).thenReturn(true);
        assertThrows(ResponseStatusException.class,()->service.query(
            new Request("Water area",area,null,null,null,List.of(other)),"owner",false));
        verify(repo).canRead(area,"owner",false);verify(repo).canRead(other,"owner",false);
        verify(repo,never()).findings(any(),anyString(),anyBoolean(),any(),any());
        verify(repo,never()).save(any(),anyString());
    }
    @Test void namedAreaResolvesOnlyFromAuthorizedAreas(){
        UUID area=UUID.randomUUID();
        when(repo.areas("owner",false)).thenReturn(List.of(new Area(area,"Powai")));
        when(repo.canRead(area,"owner",false)).thenReturn(true);
        when(repo.findings(area,"owner",false,null,null)).thenReturn(List.of());
        var answer=service.query(new Request("Water area in \"Powai\"",null,null,null,null),"owner",false);
        assertEquals(area,answer.areaId());
        assertThrows(IllegalArgumentException.class,()->service.query(
            new Request("Water area in \"Other\"",area,null,null,null),"owner",false));
    }
    @Test void historyAndReportsRequireActorScopedLookup(){
        UUID id=UUID.randomUUID();
        when(repo.answer(id,"other",false)).thenReturn(Optional.empty());
        assertThrows(ResponseStatusException.class,()->service.answer(id,"other",false));
        verify(repo).answer(id,"other",false);
    }
    @Test void reportIncludesCitationsAndLimitations(){
        UUID f=UUID.randomUUID(),e=UUID.randomUUID(),a=UUID.randomUUID();
        var source=new Source(e,UUID.randomUUID(),a,"scene","2025-01-01","license");
        var citation=new Citation(f,UUID.randomUUID(),UUID.randomUUID(),"water","exploratory",0.5,"ndwi","1",null,List.of(source));
        var answer=new Answer(UUID.randomUUID(),UUID.randomUUID(),"Water?","DETERMINISTIC","Area is 10 m².",false,
            List.of(new Claim("Area is 10 m².",f)),List.of(citation),List.of("Exploratory"),null,null,0);
        String report=service.report(answer);
        assertTrue(report.contains(f.toString()));assertTrue(report.contains(e.toString()));assertTrue(report.contains(a.toString()));
        assertTrue(report.contains("Exploratory"));assertTrue(report.contains("DETERMINISTIC"));
    }
    @Test void authorizedQueryPersistsScopedAnswer(){
        UUID area=UUID.randomUUID();when(repo.canRead(area,"owner",false)).thenReturn(true);
        when(repo.findings(area,"owner",false,null,null)).thenReturn(List.of());
        var a=service.query(new Request("Water area",area,null,null,null),"owner",false);
        assertTrue(a.abstained());verify(repo).save(a,"owner");
    }

    @Test void reviewAnswersRequireAuthorizedScopeAndCitedHumanEvidence() throws Exception {
        UUID area=UUID.randomUUID(), id=UUID.randomUUID(), job=UUID.randomUUID();
        var json=new com.fasterxml.jackson.databind.ObjectMapper();
        var source=new Source(UUID.randomUUID(),UUID.randomUUID(),null,"image","2025-03-12","test");
        var f=new Finding(id,job,area,"nutrition","meal","exploratory",0,"review","1",
            json.readTree("{\"service_date\":\"2025-03-12\"}"),json.createObjectNode(),List.of(source));
        var reader=mock(IntelligenceService.ReviewReader.class);
        var engine=new IntelligenceEngine(List.of(new BatchEvidenceAdapters.Nutrition()));
        var service=new IntelligenceService(repo,orderer,engine,reader);
        when(repo.canRead(area,"owner",false)).thenReturn(true);
        when(repo.findings(area,"owner",false,null,null)).thenReturn(List.of(f));
        when(reader.read(f)).thenReturn(Optional.of("The latest human meal review matched 1 declared items."));
        var answer=service.query(new Request("Compare declared menu with reviewed meals",area,null,null,null),"owner",false);
        assertFalse(answer.abstained());
        assertEquals(id,answer.claims().getFirst().findingId());
        assertEquals(id,answer.citations().getFirst().findingId());
        assertThrows(ResponseStatusException.class,()->service.query(
            new Request("Review nutrition",area,null,null,null),"other",false));
        verify(reader,times(1)).read(f);
    }
}
