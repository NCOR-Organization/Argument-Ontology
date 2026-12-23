import java.io.File;
import java.nio.file.*;
import java.util.*;
import java.util.stream.Collectors;
import javax.xml.parsers.DocumentBuilderFactory;
import org.w3c.dom.Element;
import org.apache.jena.query.*;
import org.apache.jena.rdf.model.ModelFactory;
import org.apache.jena.vocabulary.OWL;
import org.apache.jena.vocabulary.RDF;
import org.apache.jena.vocabulary.RDFS;
import org.semanticweb.HermiT.ReasonerFactory;
import org.semanticweb.owlapi.apibinding.OWLManager;
import org.semanticweb.owlapi.io.StringDocumentSource;
import org.semanticweb.owlapi.model.*;
import org.semanticweb.owlapi.profiles.OWL2DLProfile;
import org.semanticweb.owlapi.reasoner.OWLReasoner;

// Run from the repository root via python3 Tests/check.py.
class ArgoTest {
    static final String ARGO = "https://ncor-network.org/argo/";
    static final String LEGACY = "http://www.github/argumentsontology/";
    static final String EXAMPLES = LEGACY; // The eight existing individual names remain stable.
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
            // Each query must also flag a targeted in-memory defect.
            var bad = ModelFactory.createDefaultModel().add(g);
            switch (name) {
                case "complex-argument" -> bad.removeAll(bad.getResource(ARGO + "ARG_00000002"), RDFS.subClassOf, null);
                case "one-conclusion" -> bad.removeAll(null, bad.getProperty(OWL.NS + "qualifiedCardinality"), null);
                case "shared-conclusion" -> bad.add(bad.getResource(ARGO + "ARG_00000022"), RDF.type, OWL.FunctionalProperty);
                case "part-whole" -> bad.removeAll(bad.getResource(ARGO + "ARG_00000017"), RDFS.subPropertyOf, null);
                default -> throw new AssertionError("No negative control for " + name);
            }
            try (var run = QueryExecutionFactory.create(QueryFactory.create(query), bad)) {
                check(run.execSelect().hasNext(), "Missed injected defect: " + name);
            }
            System.out.println("PASS " + name + " (0 rows, negative control detected)");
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
        return F.getOWLClass(IRI.create((name.startsWith("ont") ? CCO : ARGO) + name));
    }
    static OWLNamedIndividual id(String name) {
        return F.getOWLNamedIndividual(IRI.create(EXAMPLES + name));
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
            under(t, "ont00000958", "ARG_00000001 ARG_00000002 ARG_00000003 ARG_00000004 ARG_00000005 ARG_00000007 ARG_00000008 ARG_00000006");
            under(t, "ont00000005", "ARG_00000011 ARG_00000012 ARG_00000013 ARG_00000016 ARG_00000015 ARG_00000014");
            under(t, "ont00000314", "ARG_00000009 ARG_00000010");
            check(!t.isEntailed(F.getOWLSubClassOfAxiom(cls("ARG_00000003"), cls("ARG_00000001"))),
                  "A sentence content alone should not imply an argument");
            System.out.println("PASS HermiT: consistent, 0 unsatisfiable named classes, 16 expected CCO classifications.");
        } finally { t.dispose(); }

        // ARG_00000017 = has premise, 21 = has conclusion, 27 = creates.
        // Import the source so the example uses the declared object properties.
        String example = "<urn:argo:example> a <http://www.w3.org/2002/07/owl#Ontology> ; " +
            "<http://www.w3.org/2002/07/owl#imports> <" + ARGO + "> .\n" +
            Files.readString(Path.of("Tests/argoTestCase.ttl"));
        var data = m.loadOntologyFromOntologyDocument(new StringDocumentSource(example));
        check(data.containsAxiom(edge("ARG_00000021", "AB", "AB3")) &&
              data.containsAxiom(edge("ARG_00000021", "AC", "AB3")) &&
              data.containsAxiom(edge("ARG_00000017", "AC", "AA3")), "Expected original example triples");
        m.addAxiom(data, edge("ARG_00000027", "creation", "AA"));
        var r = reasoners.createReasoner(data);
        try {
            check(r.isConsistent(), "Inconsistent example");
            check(!r.isEntailed(F.getOWLSameIndividualAxiom(id("AB"), id("AC"))), "Merged AB and AC");
            check(!r.isEntailed(edge("ARG_00000017", "AB", "AA3")), "Transferred a premise from AC to AB");
            check(r.isEntailed(edge("ont00001986", "creation", "AA")), "Missing has output");
            check(r.isEntailed(edge("ont00001816", "AA", "creation")), "Missing is output of");
            check(!r.isEntailed(edge("ont00001986", "AA", "AA3")), "An argument is not a process");
            m.addAxiom(data, F.getOWLDifferentIndividualsAxiom(id("AB"), id("AC")));
            r.flush();
            check(r.isConsistent(), "Distinct arguments must be able to share a conclusion");
            System.out.println("PASS shared conclusion, separate premises, creation outputs and inverse.");
            // Only the in-memory negative test asserts two explicitly distinct conclusions.
            m.addAxiom(data, edge("ARG_00000021", "AB", "AA3"));
            m.addAxiom(data, F.getOWLDifferentIndividualsAxiom(id("AA3"), id("AB3")));
            r.flush();
            check(!r.isConsistent(), "AB cannot have two distinct conclusions");
            System.out.println("PASS negative control: two distinct conclusions for AB rejected.");
        } finally { r.dispose(); }
    }
    static void compatibility(OWLOntology root) throws Exception {
        var m = root.getOWLOntologyManager();
        var legacy = m.loadOntology(IRI.create(LEGACY));
        check(legacy.getDirectImports().equals(Set.of(root)), "The legacy entry must import only ARGO");
        var extra = violations(legacy);
        extra.removeAll(violations(root));
        check(extra.isEmpty(), "Additional compatibility profile violations: " + extra);
        var graph = ModelFactory.createDefaultModel().read(SOURCE.toUri().toString(), "TURTLE");
        var rows = Files.readAllLines(Path.of("Identifiers/registry.csv"));
        Set<String> before = new HashSet<>(), after = new HashSet<>();
        int classes = 0, properties = 0, annotations = 0;
        // This inventory contains unquoted fields without embedded commas.
        for (String row : rows.subList(1, rows.size())) {
            var a = row.split(",", -1);
            check(a.length == 4 && a[3].matches("https://ncor-network[.]org/argo/ARG_[0-9]{8}"), "Invalid row " + row);
            check(before.add(a[2]) && after.add(a[3]), "Duplicate mapping " + row);
            var entity = graph.getResource(a[3]);
            check(entity.hasProperty(RDF.type, graph.getResource(OWL.NS + a[0])), "Wrong entity type " + row);
            var label = entity.getProperty(RDFS.label);
            check(a[1].equals(label == null ? "" : label.getString()), "Wrong label " + row);
            check(!graph.containsResource(graph.getResource(a[2])), "Legacy term in canonical graph " + row);
            IRI from = IRI.create(a[2]), to = IRI.create(a[3]);
            switch (a[0]) {
                case "Class" -> {
                    classes++;
                    check(legacy.containsAxiom(F.getOWLEquivalentClassesAxiom(
                        F.getOWLClass(from), F.getOWLClass(to))), "Missing class mapping " + row);
                }
                case "ObjectProperty" -> {
                    properties++;
                    check(legacy.containsAxiom(F.getOWLEquivalentObjectPropertiesAxiom(
                        F.getOWLObjectProperty(from), F.getOWLObjectProperty(to))), "Missing property mapping " + row);
                }
                case "AnnotationProperty" -> annotations++;
                default -> throw new AssertionError(row);
            }
        }
        check(classes == 16 && properties == 22 && annotations == 1, "Check the 39 mappings");
        check(legacy.getLogicalAxiomCount() == 38, "Unexpected logical change in compatibility file");

        // Use old names as input. Check new names and the reverse direction by entailment.
        var ex = m.loadOntologyFromOntologyDocument(new StringDocumentSource(
            "<urn:argo:compatibility-example> a <" + OWL.NS + "Ontology> ; <" +
            OWL.NS + "imports> <" + LEGACY + "> ."));
        check(ex.getDirectImports().equals(Set.of(legacy)), "Failed to resolve the legacy import");
        m.addAxiom(ex, F.getOWLClassAssertionAxiom(F.getOWLClass(
            IRI.create("http://www.github/argumentsontology#complexargument")), id("AC")));
        for (String arg : List.of("AB", "AC")) {
            m.addAxiom(ex, F.getOWLObjectPropertyAssertionAxiom(
                F.getOWLObjectProperty(IRI.create(LEGACY + "hasConclusion")), id(arg), id("AB3")));
        }
        m.addAxiom(ex, F.getOWLDifferentIndividualsAxiom(id("AB"), id("AC")));
        m.addAxiom(ex, edge("ARG_00000027", "creation", "AC"));
        var r = new ReasonerFactory().createReasoner(ex);
        try {
            check(r.isConsistent(), "Legacy assertions conflict");
            check(r.isEntailed(F.getOWLClassAssertionAxiom(cls("ARG_00000002"), id("AC"))),
                  "Missed legacy hash IRI");
            check(r.isEntailed(edge("ARG_00000021", "AB", "AB3")), "Missing NCOR assertion");
            check(r.isEntailed(F.getOWLObjectPropertyAssertionAxiom(
                F.getOWLObjectProperty(IRI.create(LEGACY + "creates")), id("creation"), id("AC"))),
                "Missing legacy assertion");
            check(r.isEntailed(edge("ont00001986", "creation", "AC")), "Missing CCO output");
            System.out.println("PASS 39 registry rows, legacy imports, hash IRI and both mapping directions.");
        } finally { r.dispose(); }
    }
    public static void main(String[] args) throws Exception {
        sparql();
        var root = load();
        reason(root);
        compatibility(root);
    }
}
