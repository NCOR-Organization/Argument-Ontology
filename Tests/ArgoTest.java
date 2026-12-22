import java.io.File;
import java.nio.file.*;
import java.util.*;
import java.util.stream.Collectors;
import javax.xml.parsers.DocumentBuilderFactory;
import org.w3c.dom.Element;
import org.apache.jena.query.*;
import org.apache.jena.rdf.model.ModelFactory;
import org.semanticweb.HermiT.ReasonerFactory;
import org.semanticweb.owlapi.apibinding.OWLManager;
import org.semanticweb.owlapi.io.StringDocumentSource;
import org.semanticweb.owlapi.model.*;
import org.semanticweb.owlapi.profiles.OWL2DLProfile;
import org.semanticweb.owlapi.reasoner.OWLReasoner;

// Run from the repository root via python3 Tests/check.py.
class ArgoTest {
    static final String ARGO = "http://www.github/argumentsontology/";
    static final String CCO = "https://www.commoncoreontologies.org/";
    static final String EVENT = CCO + "2026-08-13/EventOntology";
    static final Path SOURCE = Path.of("Ontology/argo.ttl");
    static final OWLDataFactory F = OWLManager.getOWLDataFactory();

    static void check(boolean ok, String why) {
        if (!ok) throw new AssertionError(why);
    }

    static void sparql() throws Exception {
        var g = ModelFactory.createDefaultModel().read(SOURCE.toUri().toString(), "TURTLE");
        for (String name : List.of("complex-argument", "one-conclusion", "shared-conclusion", "part-whole")) {
            var query = Files.readString(Path.of("Tests/sparql/" + name + ".sparql"));
            try (var run = QueryExecutionFactory.create(QueryFactory.create(query), g)) {
                var rows = run.execSelect();
                if (rows.hasNext()) throw new AssertionError(name + " violation: " + rows.next());
            }
            System.out.println("PASS " + name + " (0 rows)");
        }
        check(!g.contains(g.createResource(CCO + "ont00000958"), null),
              "Load the ICE definition from CCO");
    }

    static OWLOntology load() throws Exception {
        var m = OWLManager.createOWLOntologyManager();
        var xml = new File("Ontology/catalog-v001.xml");
        var factory = DocumentBuilderFactory.newInstance();
        factory.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);
        var nodes = factory.newDocumentBuilder().parse(xml).getElementsByTagName("uri");
        Map<IRI, IRI> paths = new HashMap<>();
        for (int n = 0; n < nodes.getLength(); n++) {
            var entry = (Element) nodes.item(n);
            File path = new File(xml.getParentFile(), entry.getAttribute("uri"));
            check(path.isFile(), "Missing file " + path);
            paths.put(IRI.create(entry.getAttribute("name")), IRI.create(path));
        }
        m.getIRIMappers().clear();
        m.getIRIMappers().add(iri -> {
            check(paths.containsKey(iri), "Unmapped import " + iri);
            return paths.get(iri);
        });
        var root = m.loadOntologyFromOntologyDocument(SOURCE.toFile());
        check(root.getOntologyID().getOntologyIRI().get().toString().equals(ARGO), "Changed ontology IRI");
        check(root.getImportsDeclarations().stream().anyMatch(d -> d.getIRI().toString().equals(EVENT)),
              "Expected the dated CCO Event import");
        var event = root.getDirectImports().stream().filter(o ->
            o.getOntologyID().getVersionIRI().get().toString().equals(EVENT)).findFirst().orElseThrow();
        check(root.getImportsClosure().size() == 7 && event.getImportsClosure().size() == 6,
              "Expected ARGO, five CCO modules and BFO");
        var baseline = violations(event);
        var added = violations(root);
        added.removeAll(baseline);
        check(added.isEmpty(), "New OWL 2 DL profile violations " + added);
        check(baseline.stream().allMatch(v -> v.contains("skos/core#changeNote") &&
              v.contains("undeclared annotation property")), "Unexpected CCO profile result " + baseline);
        System.out.println("PASS offline imports. OWL 2 DL profile: " + baseline.size()
            + " inherited CCO skos:changeNote violations, 0 new.");
        return root;
    }

    static Set<String> violations(OWLOntology o) {
        return new OWL2DLProfile().checkOntology(o).getViolations().stream()
            .map(Object::toString).collect(Collectors.toSet());
    }

    static OWLClass cls(String name) {
        return F.getOWLClass(IRI.create(name.startsWith("ont") ? CCO + name :
            name.startsWith("#") ? ARGO.substring(0, ARGO.length() - 1) + name : ARGO + name));
    }
    static OWLNamedIndividual id(String name) {
        return F.getOWLNamedIndividual(IRI.create(ARGO + name));
    }
    static OWLAxiom edge(String p, String a, String b) {
        return F.getOWLObjectPropertyAssertionAxiom(
            F.getOWLObjectProperty(IRI.create((p.startsWith("ont") ? CCO : ARGO) + p)), id(a), id(b));
    }
    static void under(OWLReasoner r, String parent, String names) {
        for (String name : names.split(" ")) {
            check(r.isEntailed(F.getOWLSubClassOfAxiom(cls(name), cls(parent))), "Check parent of " + name);
        }
    }

    static void reason(OWLOntology root) throws Exception {
        var m = root.getOWLOntologyManager();
        var reasoners = new ReasonerFactory();
        var t = reasoners.createReasoner(root);
        try {
            check(t.isConsistent(), "Inconsistent ontology");
            var unsat = t.getUnsatisfiableClasses().getEntitiesMinusBottom();
            check(unsat.isEmpty(), "Unsatisfiable classes " + unsat);
            under(t, "ont00000958", "argument #complexargument sentencecontent statement premise conclusion subconclusion supposition");
            under(t, "ont00000005", "languageact actofaccepting actofaffirming actofarguing actofargumentcreation actofinferring");
            under(t, "ont00000314", "expression sentence");
            check(!t.isEntailed(F.getOWLSubClassOfAxiom(cls("sentencecontent"), cls("argument"))),
                  "A sentence content alone should not imply an argument");
            System.out.println("PASS HermiT: consistent, 0 unsatisfiable named classes, 16 expected CCO classifications.");
        } finally { t.dispose(); }

        // Import the source so the example uses the declared object properties.
        String example = "<urn:argo:example> a <http://www.w3.org/2002/07/owl#Ontology> ; " +
            "<http://www.w3.org/2002/07/owl#imports> <" + ARGO + "> .\n" +
            Files.readString(Path.of("Tests/argoTestCase.ttl"));
        var data = m.loadOntologyFromOntologyDocument(new StringDocumentSource(example));
        check(data.containsAxiom(edge("hasConclusion", "AB", "AB3")) &&
              data.containsAxiom(edge("hasConclusion", "AC", "AB3")) &&
              data.containsAxiom(edge("hasPremise", "AC", "AA3")), "Expected original example triples");
        m.addAxiom(data, edge("creates", "creation", "AA"));
        var r = reasoners.createReasoner(data);
        try {
            check(r.isConsistent(), "Inconsistent example");
            check(!r.isEntailed(F.getOWLSameIndividualAxiom(id("AB"), id("AC"))), "Merged AB and AC");
            check(!r.isEntailed(edge("hasPremise", "AB", "AA3")), "Transferred a premise from AC to AB");
            check(r.isEntailed(edge("ont00001986", "creation", "AA")), "Missing has output");
            check(r.isEntailed(edge("ont00001816", "AA", "creation")), "Missing is output of");
            check(!r.isEntailed(edge("ont00001986", "AA", "AA3")), "An argument is not a process");
            m.addAxiom(data, F.getOWLDifferentIndividualsAxiom(id("AB"), id("AC")));
            r.flush();
            check(r.isConsistent(), "Distinct arguments must be able to share a conclusion");
            System.out.println("PASS shared conclusion, separate premises, creation outputs and inverse.");
            // Only the in-memory negative test asserts two explicitly distinct conclusions.
            m.addAxiom(data, edge("hasConclusion", "AB", "AA3"));
            m.addAxiom(data, F.getOWLDifferentIndividualsAxiom(id("AA3"), id("AB3")));
            r.flush();
            check(!r.isConsistent(), "AB cannot have two distinct conclusions");
            System.out.println("PASS negative control: two distinct conclusions for AB rejected.");
        } finally { r.dispose(); }
    }
    public static void main(String[] args) throws Exception {
        sparql();
        reason(load());
    }
}
